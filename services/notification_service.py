"""
TravelGuard AI — Notification Service
Handles multi-channel notifications and WebSocket broadcasting.
Supports role-filtered broadcasts (admin vs passenger).
"""

from __future__ import annotations
import asyncio
from datetime import datetime
from typing import TYPE_CHECKING
from models import AgentAction, AgentActionType, WebSocketMessage

if TYPE_CHECKING:
    from fastapi import WebSocket


class _WSConnection:
    """Wrapper around a WebSocket with role/traveler info."""
    __slots__ = ("ws", "role", "traveler_id")

    def __init__(self, ws: "WebSocket", role: str = "unknown", traveler_id: str | None = None):
        self.ws = ws
        self.role = role
        self.traveler_id = traveler_id


class NotificationService:
    def __init__(self):
        self.activity_log: list[AgentAction] = []
        self.connections: list[_WSConnection] = []
        self._action_counter = 0

    def register(self, ws: "WebSocket", role: str = "unknown", traveler_id: str | None = None):
        self.connections.append(_WSConnection(ws, role, traveler_id))

    def unregister(self, ws: "WebSocket"):
        self.connections = [c for c in self.connections if c.ws is not ws]

    def _next_id(self) -> str:
        self._action_counter += 1
        return f"ACT-{self._action_counter:04d}"

    async def log_action(
        self,
        action_type: AgentActionType,
        title: str,
        description: str,
        details: dict | None = None,
        itinerary_id: str = "",
        disruption_id: str = "",
        broadcast: bool = True,
    ) -> AgentAction:
        action = AgentAction(
            id=self._next_id(),
            timestamp=datetime.now(),
            action_type=action_type,
            title=title,
            description=description,
            details=details or {},
            itinerary_id=itinerary_id,
            disruption_id=disruption_id,
        )
        self.activity_log.append(action)

        if broadcast:
            await self.broadcast(WebSocketMessage(
                type=action_type.value,
                data=action.model_dump(mode="json"),
                timestamp=datetime.now(),
            ))

        return action

    async def broadcast(self, message: WebSocketMessage, target_traveler_id: str | None = None):
        """Send message to connected WebSocket clients.
        
        If target_traveler_id is set, only send to that specific passenger
        AND all admins. Otherwise, broadcast to everyone.
        """
        dead = []
        data = message.model_dump(mode="json")
        for conn in self.connections:
            try:
                if target_traveler_id:
                    # Send only to the targeted passenger + all admins
                    if conn.role == "admin" or conn.traveler_id == target_traveler_id:
                        await conn.ws.send_json(data)
                else:
                    await conn.ws.send_json(data)
            except Exception:
                dead.append(conn)
        for conn in dead:
            self.connections = [c for c in self.connections if c is not conn]

    async def send_to_passenger(self, traveler_id: str, message: WebSocketMessage):
        """Send a message only to a specific passenger."""
        dead = []
        data = message.model_dump(mode="json")
        for conn in self.connections:
            if conn.traveler_id == traveler_id:
                try:
                    await conn.ws.send_json(data)
                except Exception:
                    dead.append(conn)
        for conn in dead:
            self.connections = [c for c in self.connections if c is not conn]

    async def notify_traveler(
        self,
        traveler_name: str,
        phone: str,
        email: str,
        message: str,
        itinerary_id: str = "",
        disruption_id: str = "",
    ):
        """Simulate sending SMS/Email/Push notification."""
        notification_details = {
            "channels": ["sms", "email", "push"],
            "traveler": traveler_name,
            "phone": phone,
            "email": email,
            "message": message,
            "status": "delivered",
        }

        await self.log_action(
            action_type=AgentActionType.NOTIFICATION_SENT,
            title="📱 Traveler Notified",
            description=f"Notification sent to {traveler_name}",
            details=notification_details,
            itinerary_id=itinerary_id,
            disruption_id=disruption_id,
        )

    def get_recent_actions(self, limit: int = 50) -> list[AgentAction]:
        return list(reversed(self.activity_log[-limit:]))


# Singleton
notification_service = NotificationService()
