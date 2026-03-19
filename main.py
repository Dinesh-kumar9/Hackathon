"""
TravelGuard AI — Main FastAPI Application
REST API + WebSocket for real-time travel disruption management.
Dual-panel: Passenger Panel + Admin (Airline) Panel with auth.
"""

from __future__ import annotations
import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, Request, Response, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

import config
from models import DashboardStats
from services.disruption_monitor import disruption_monitor
from services.itinerary_manager import itinerary_manager
from services.notification_service import notification_service
from services.decision_engine import decision_engine
from services.rebooking_engine import rebooking_engine


# ─── Auth Helpers ─────────────────────────────────────────

def _make_token(username: str) -> str:
    """Simple token = hash(username + secret)."""
    return hashlib.sha256(f"{username}:{config.SECRET_KEY}".encode()).hexdigest()


def _get_current_user(request: Request) -> dict | None:
    """Extract user from session cookie."""
    token = request.cookies.get("tg_session")
    username = request.cookies.get("tg_user")
    if not token or not username:
        return None
    user = config.USERS.get(username)
    if not user:
        return None
    if token != _make_token(username):
        return None
    return {"username": username, **user}


def _require_user(request: Request) -> dict:
    user = _get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def _require_admin(request: Request) -> dict:
    user = _require_user(request)
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def _require_passenger(request: Request) -> dict:
    user = _require_user(request)
    if user["role"] != "passenger":
        raise HTTPException(status_code=403, detail="Passenger access required")
    return user


# ─── App Lifecycle ────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"\n{'='*60}")
    print(f"  🛫  {config.APP_NAME} v{config.VERSION}")
    print(f"  {config.APP_DESCRIPTION}")
    print(f"{'='*60}")
    print(f"  📡 Passenger Panel:  http://localhost:8000/passenger")
    print(f"  📡 Admin Panel:      http://localhost:8000/admin")
    print(f"  📡 API Docs:         http://localhost:8000/docs")
    print(f"  ⏱️  Auto-disruption:  every {config.DISRUPTION_CHECK_INTERVAL}s")
    print(f"{'='*60}\n")

    # Start background disruption monitor
    disruption_monitor.start()
    yield
    disruption_monitor.stop()


app = FastAPI(
    title=config.APP_NAME,
    description=config.APP_DESCRIPTION,
    version=config.VERSION,
    lifespan=lifespan,
)

# Serve static files (dashboard)
app.mount("/static", StaticFiles(directory="static"), name="static")


# ─── Page Routes ──────────────────────────────────────────

@app.get("/")
async def root():
    return RedirectResponse(url="/passenger")


@app.get("/passenger", response_class=FileResponse)
async def passenger_page():
    return FileResponse("static/passenger.html")


@app.get("/admin", response_class=FileResponse)
async def admin_page():
    return FileResponse("static/admin.html")


# ─── Auth API ─────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


@app.post("/api/login")
async def login(body: LoginRequest, response: Response):
    user = config.USERS.get(body.username)
    if not user or user["password"] != body.password:
        return JSONResponse(
            content={"error": "Invalid username or password"},
            status_code=401,
        )
    token = _make_token(body.username)
    response = JSONResponse(content={
        "status": "ok",
        "role": user["role"],
        "name": user["name"],
        "username": body.username,
        "traveler_id": user.get("traveler_id"),
    })
    response.set_cookie("tg_session", token, httponly=True, samesite="lax", max_age=86400)
    response.set_cookie("tg_user", body.username, httponly=False, samesite="lax", max_age=86400)
    return response


@app.get("/api/me")
async def get_me(request: Request):
    user = _get_current_user(request)
    if not user:
        return JSONResponse(content={"authenticated": False}, status_code=401)
    return JSONResponse(content={
        "authenticated": True,
        "username": user["username"],
        "role": user["role"],
        "name": user["name"],
        "traveler_id": user.get("traveler_id"),
    })


@app.post("/api/logout")
async def logout():
    response = JSONResponse(content={"status": "logged_out"})
    response.delete_cookie("tg_session")
    response.delete_cookie("tg_user")
    return response


# ─── Passenger API ────────────────────────────────────────

@app.get("/api/my-itineraries")
async def get_my_itineraries(request: Request):
    user = _require_passenger(request)
    itineraries = itinerary_manager.get_all()
    my_itineraries = [
        itin for itin in itineraries
        if itin.traveler_id == user["traveler_id"]
    ]
    return JSONResponse(content=[
        itin.model_dump(mode="json") for itin in my_itineraries
    ])


class DisruptionResponse(BaseModel):
    disruption_id: str
    action: str  # "accept_rebook", "request_refund", "decline"
    option_index: int | None = None  # which alternative to pick (for accept_rebook)


@app.post("/api/respond-disruption")
async def respond_disruption(body: DisruptionResponse, request: Request):
    user = _require_passenger(request)

    if body.action not in ("accept_rebook", "request_refund", "decline"):
        return JSONResponse(
            content={"error": "Invalid action. Use: accept_rebook, request_refund, decline"},
            status_code=400,
        )

    try:
        result = await decision_engine.process_passenger_response(
            disruption_id=body.disruption_id,
            action=body.action,
            option_index=body.option_index if body.option_index is not None else 0,
            traveler_id=user["traveler_id"],
        )
    except Exception as e:
        print(f"[respond_disruption] Error processing response: {e}")
        import traceback
        traceback.print_exc()
        return JSONResponse(
            content={"error": f"Server error while processing: {str(e)}"},
            status_code=500,
        )

    if "error" in result:
        return JSONResponse(content=result, status_code=400)
    return JSONResponse(content=result)


@app.get("/api/my-pending-disruptions")
async def get_my_pending(request: Request):
    user = _require_passenger(request)
    pending = decision_engine.get_pending_for_traveler(user["traveler_id"])
    return JSONResponse(content=pending)


# ─── Admin API (existing + protected) ────────────────────

@app.get("/api/itineraries")
async def get_itineraries(request: Request):
    _require_admin(request)
    itineraries = itinerary_manager.get_all()
    return JSONResponse(content=[
        itin.model_dump(mode="json") for itin in itineraries
    ])


@app.get("/api/itineraries/{itinerary_id}")
async def get_itinerary(itinerary_id: str, request: Request):
    _require_user(request)
    itin = itinerary_manager.get(itinerary_id)
    if not itin:
        return JSONResponse(content={"error": "Not found"}, status_code=404)
    return JSONResponse(content=itin.model_dump(mode="json"))


@app.get("/api/activity-log")
async def get_activity_log(request: Request, limit: int = Query(default=50, le=200)):
    _require_admin(request)
    actions = notification_service.get_recent_actions(limit)
    return JSONResponse(content=[
        action.model_dump(mode="json") for action in actions
    ])


@app.get("/api/stats")
async def get_stats(request: Request):
    _require_admin(request)
    stats = DashboardStats(
        active_itineraries=len([i for i in itinerary_manager.get_all() if i.status == "active"]),
        disruptions_detected=len(disruption_monitor.disruption_history),
        auto_rebookings=decision_engine.disruptions_handled,
        money_saved=decision_engine.total_saved,
        avg_response_time="< 30s",
    )
    return JSONResponse(content=stats.model_dump(mode="json"))


@app.get("/api/disruption-history")
async def get_disruption_history(request: Request):
    _require_admin(request)
    return JSONResponse(content=[
        event.model_dump(mode="json")
        for event in reversed(disruption_monitor.disruption_history)
    ])


@app.get("/api/booking-history")
async def get_booking_history(request: Request):
    _require_admin(request)
    return JSONResponse(content=rebooking_engine.get_booking_history())


@app.post("/api/simulate-disruption")
async def simulate_disruption(
    request: Request,
    itinerary_id: str = Query(...),
    segment_index: int | None = Query(default=None),
):
    """Manually trigger a disruption for demo (admin only)."""
    _require_admin(request)
    try:
        event = await disruption_monitor.trigger_manual_disruption(
            itinerary_id, segment_index
        )
    except Exception as e:
        import traceback
        trace = traceback.format_exc()
        return JSONResponse(status_code=500, content={"error": f"Crash: {str(e)}\n{trace}"})
    
    if not event:
        return JSONResponse(
            content={"error": "No eligible flight segment found to disrupt"},
            status_code=400,
        )
    return JSONResponse(content={
        "status": "disruption_triggered",
        "event": event.model_dump(mode="json"),
    })


@app.post("/api/reset")
async def reset_system(request: Request):
    """Reset all data to initial state for a fresh demo (admin only)."""
    _require_admin(request)
    disruption_monitor.disruption_history.clear()
    notification_service.activity_log.clear()
    notification_service._action_counter = 0
    rebooking_engine.completed_bookings.clear()
    decision_engine.disruptions_handled = 0
    decision_engine.total_saved = 0.0
    decision_engine.pending_disruptions.clear()
    itinerary_manager.itineraries.clear()
    itinerary_manager._load_sample_data()
    rebooking_engine.alternatives_pool = __import__("mock_data").get_alternative_flights_pool()
    return JSONResponse(content={"status": "reset_complete"})


# ─── WebSocket ────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    # Read role info from cookies
    cookies = websocket.cookies
    username = cookies.get("tg_user", "")
    token = cookies.get("tg_session", "")
    user = config.USERS.get(username)

    role = "unknown"
    traveler_id = None
    if user and token == _make_token(username):
        role = user["role"]
        traveler_id = user.get("traveler_id")

    notification_service.register(websocket, role=role, traveler_id=traveler_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        notification_service.unregister(websocket)


# ─── Run ──────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
