"""
TravelGuard AI — Pydantic Models
All data schemas used across the system.
"""

from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime


# ─── Enums ────────────────────────────────────────────────

class FlightStatus(str, Enum):
    ON_TIME = "on_time"
    DELAYED = "delayed"
    CANCELLED = "cancelled"
    DIVERTED = "diverted"
    BOARDING = "boarding"
    DEPARTED = "departed"
    LANDED = "landed"


class DisruptionType(str, Enum):
    DELAY = "delay"
    CANCELLATION = "cancellation"
    GATE_CHANGE = "gate_change"
    DIVERSION = "diversion"


class DisruptionSeverity(str, Enum):
    LOW = "low"           # Minor delay < 60 min
    MEDIUM = "medium"     # Significant delay 60-180 min
    HIGH = "high"         # Major delay > 180 min or cancellation
    CRITICAL = "critical" # Cancellation with tight connections


class SeatPreference(str, Enum):
    WINDOW = "window"
    AISLE = "aisle"
    MIDDLE = "middle"
    ANY = "any"


class RiskTolerance(str, Enum):
    AUTO_REBOOK = "auto_rebook"       # Agent rebooks automatically
    SUGGEST_FIRST = "suggest_first"   # Agent suggests, waits for approval
    NOTIFY_ONLY = "notify_only"       # Agent only notifies, no action


class AgentActionType(str, Enum):
    DISRUPTION_DETECTED = "disruption_detected"
    ANALYZING_IMPACT = "analyzing_impact"
    SEARCHING_ALTERNATIVES = "searching_alternatives"
    EVALUATING_OPTIONS = "evaluating_options"
    REBOOKING = "rebooking"
    REBOOKED = "rebooked"
    ITINERARY_UPDATED = "itinerary_updated"
    NOTIFICATION_SENT = "notification_sent"
    WAITING = "waiting"
    ESCALATED = "escalated"
    ERROR = "error"


class SegmentType(str, Enum):
    FLIGHT = "flight"
    HOTEL = "hotel"
    CAR_RENTAL = "car_rental"


# ─── Core Models ──────────────────────────────────────────

class Flight(BaseModel):
    flight_number: str
    airline: str
    origin: str
    origin_city: str
    destination: str
    destination_city: str
    departure: datetime
    arrival: datetime
    status: FlightStatus = FlightStatus.ON_TIME
    delay_minutes: int = 0
    gate: str = ""
    terminal: str = ""
    price: float = 0.0
    seat_class: str = "economy"


class Hotel(BaseModel):
    name: str
    location: str
    check_in: datetime
    check_out: datetime
    price_per_night: float
    confirmation_code: str = ""


class CarRental(BaseModel):
    company: str
    pickup_location: str
    pickup_time: datetime
    dropoff_time: datetime
    price_per_day: float
    confirmation_code: str = ""


# ─── Itinerary ────────────────────────────────────────────

class ItinerarySegment(BaseModel):
    segment_type: SegmentType
    flight: Optional[Flight] = None
    hotel: Optional[Hotel] = None
    car_rental: Optional[CarRental] = None
    is_disrupted: bool = False
    original_details: Optional[str] = None  # stores what it was before rebooking


class Itinerary(BaseModel):
    id: str
    traveler_name: str
    traveler_id: str
    trip_name: str
    segments: list[ItinerarySegment] = []
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


# ─── Traveler ─────────────────────────────────────────────

class TravelerPreferences(BaseModel):
    budget_cap: float = 15000.0            # max price for rebooking (INR)
    preferred_airlines: list[str] = []
    seat_preference: SeatPreference = SeatPreference.WINDOW
    risk_tolerance: RiskTolerance = RiskTolerance.AUTO_REBOOK
    loyalty_programs: list[str] = []
    max_layover_hours: float = 4.0


class TravelerProfile(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    preferences: TravelerPreferences = Field(default_factory=TravelerPreferences)


# ─── Events & Actions ────────────────────────────────────

class DisruptionEvent(BaseModel):
    id: str
    itinerary_id: str
    segment_index: int
    disruption_type: DisruptionType
    severity: DisruptionSeverity
    description: str
    delay_minutes: int = 0
    timestamp: datetime = Field(default_factory=datetime.now)
    resolved: bool = False


class RebookingOption(BaseModel):
    flight: Flight
    score: float = 0.0
    reasons: list[str] = []
    price_difference: float = 0.0


class AgentAction(BaseModel):
    id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    action_type: AgentActionType
    title: str
    description: str
    details: dict = {}
    itinerary_id: str = ""
    disruption_id: str = ""


# ─── API Response Models ─────────────────────────────────

class DashboardStats(BaseModel):
    active_itineraries: int = 0
    disruptions_detected: int = 0
    auto_rebookings: int = 0
    money_saved: float = 0.0
    avg_response_time: str = "< 30s"


class WebSocketMessage(BaseModel):
    type: str
    data: dict = {}
    timestamp: datetime = Field(default_factory=datetime.now)
