"""
TravelGuard AI — Mock Data
Realistic sample data for the hackathon demo.
"""

from datetime import datetime, timedelta
from models import (
    Flight, FlightStatus, Hotel, CarRental,
    Itinerary, ItinerarySegment, SegmentType,
    TravelerProfile, TravelerPreferences,
    SeatPreference, RiskTolerance,
)

# ─── Helper ───────────────────────────────────────────────

def _dt(day_offset: int, hour: int, minute: int = 0) -> datetime:
    """Create a datetime relative to today."""
    base = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
    return base + timedelta(days=day_offset)


# ─── Traveler Profiles ───────────────────────────────────

TRAVELERS: dict[str, TravelerProfile] = {
    "T001": TravelerProfile(
        id="T001",
        name="Dinesh Kumar",
        email="dinesh@example.com",
        phone="+91-98765-43210",
        preferences=TravelerPreferences(
            budget_cap=12000.0,
            preferred_airlines=["IndiGo", "Vistara", "Air India"],
            seat_preference=SeatPreference.WINDOW,
            risk_tolerance=RiskTolerance.AUTO_REBOOK,
            loyalty_programs=["IndiGo BluChip"],
            max_layover_hours=3.0,
        ),
    ),
    "T002": TravelerProfile(
        id="T002",
        name="Priya Sharma",
        email="priya@example.com",
        phone="+91-87654-32109",
        preferences=TravelerPreferences(
            budget_cap=20000.0,
            preferred_airlines=["Vistara", "Air India"],
            seat_preference=SeatPreference.AISLE,
            risk_tolerance=RiskTolerance.SUGGEST_FIRST,
            loyalty_programs=["Vistara Club"],
            max_layover_hours=4.0,
        ),
    ),
    "T003": TravelerProfile(
        id="T003",
        name="Arjun Patel",
        email="arjun@example.com",
        phone="+91-76543-21098",
        preferences=TravelerPreferences(
            budget_cap=8000.0,
            preferred_airlines=["IndiGo", "SpiceJet"],
            seat_preference=SeatPreference.ANY,
            risk_tolerance=RiskTolerance.AUTO_REBOOK,
            loyalty_programs=[],
            max_layover_hours=2.0,
        ),
    ),
}


# ─── Sample Flights ──────────────────────────────────────

def get_sample_flights() -> list[Flight]:
    return [
        Flight(
            flight_number="6E-2041",
            airline="IndiGo",
            origin="DEL", origin_city="New Delhi",
            destination="BOM", destination_city="Mumbai",
            departure=_dt(1, 6, 30),
            arrival=_dt(1, 8, 45),
            status=FlightStatus.ON_TIME,
            gate="A12", terminal="T1",
            price=4500.0, seat_class="economy",
        ),
        Flight(
            flight_number="UK-955",
            airline="Vistara",
            origin="BOM", origin_city="Mumbai",
            destination="GOI", destination_city="Goa",
            departure=_dt(1, 11, 0),
            arrival=_dt(1, 12, 15),
            status=FlightStatus.ON_TIME,
            gate="B7", terminal="T2",
            price=5200.0, seat_class="economy",
        ),
        Flight(
            flight_number="AI-680",
            airline="Air India",
            origin="DEL", origin_city="New Delhi",
            destination="BLR", destination_city="Bangalore",
            departure=_dt(2, 9, 0),
            arrival=_dt(2, 12, 0),
            status=FlightStatus.ON_TIME,
            gate="C3", terminal="T3",
            price=6800.0, seat_class="economy",
        ),
        Flight(
            flight_number="SG-8169",
            airline="SpiceJet",
            origin="BLR", origin_city="Bangalore",
            destination="HYD", destination_city="Hyderabad",
            departure=_dt(2, 14, 30),
            arrival=_dt(2, 15, 45),
            status=FlightStatus.ON_TIME,
            gate="D1", terminal="T1",
            price=3200.0, seat_class="economy",
        ),
        Flight(
            flight_number="6E-5123",
            airline="IndiGo",
            origin="HYD", origin_city="Hyderabad",
            destination="CCU", destination_city="Kolkata",
            departure=_dt(3, 7, 0),
            arrival=_dt(3, 9, 30),
            status=FlightStatus.ON_TIME,
            gate="A5", terminal="T1",
            price=5500.0, seat_class="economy",
        ),
    ]


# ─── Alternative Flights Pool (for rebooking) ────────────

def get_alternative_flights_pool() -> dict[str, list[Flight]]:
    """Alternative flights keyed by route (origin-destination)."""
    return {
        "DEL-BOM": [
            Flight(
                flight_number="UK-963", airline="Vistara",
                origin="DEL", origin_city="New Delhi",
                destination="BOM", destination_city="Mumbai",
                departure=_dt(1, 7, 45), arrival=_dt(1, 10, 0),
                gate="B3", terminal="T3",
                price=7200.0, seat_class="economy",
            ),
            Flight(
                flight_number="AI-865", airline="Air India",
                origin="DEL", origin_city="New Delhi",
                destination="BOM", destination_city="Mumbai",
                departure=_dt(1, 8, 15), arrival=_dt(1, 10, 30),
                gate="C8", terminal="T3",
                price=6100.0, seat_class="economy",
            ),
            Flight(
                flight_number="SG-8702", airline="SpiceJet",
                origin="DEL", origin_city="New Delhi",
                destination="BOM", destination_city="Mumbai",
                departure=_dt(1, 9, 0), arrival=_dt(1, 11, 15),
                gate="A1", terminal="T1",
                price=3800.0, seat_class="economy",
            ),
            Flight(
                flight_number="6E-2155", airline="IndiGo",
                origin="DEL", origin_city="New Delhi",
                destination="BOM", destination_city="Mumbai",
                departure=_dt(1, 10, 30), arrival=_dt(1, 12, 45),
                gate="A9", terminal="T1",
                price=4100.0, seat_class="economy",
            ),
        ],
        "BOM-GOI": [
            Flight(
                flight_number="6E-5312", airline="IndiGo",
                origin="BOM", origin_city="Mumbai",
                destination="GOI", destination_city="Goa",
                departure=_dt(1, 12, 0), arrival=_dt(1, 13, 15),
                gate="A4", terminal="T1",
                price=4800.0, seat_class="economy",
            ),
            Flight(
                flight_number="AI-441", airline="Air India",
                origin="BOM", origin_city="Mumbai",
                destination="GOI", destination_city="Goa",
                departure=_dt(1, 13, 30), arrival=_dt(1, 14, 45),
                gate="C2", terminal="T2",
                price=5600.0, seat_class="economy",
            ),
        ],
        "DEL-BLR": [
            Flight(
                flight_number="6E-884", airline="IndiGo",
                origin="DEL", origin_city="New Delhi",
                destination="BLR", destination_city="Bangalore",
                departure=_dt(2, 10, 0), arrival=_dt(2, 13, 0),
                gate="A7", terminal="T1",
                price=5400.0, seat_class="economy",
            ),
            Flight(
                flight_number="UK-843", airline="Vistara",
                origin="DEL", origin_city="New Delhi",
                destination="BLR", destination_city="Bangalore",
                departure=_dt(2, 11, 30), arrival=_dt(2, 14, 30),
                gate="B5", terminal="T3",
                price=8200.0, seat_class="premium economy",
            ),
        ],
        "BLR-HYD": [
            Flight(
                flight_number="6E-7781", airline="IndiGo",
                origin="BLR", origin_city="Bangalore",
                destination="HYD", destination_city="Hyderabad",
                departure=_dt(2, 15, 30), arrival=_dt(2, 16, 45),
                gate="A2", terminal="T1",
                price=2900.0, seat_class="economy",
            ),
            Flight(
                flight_number="AI-514", airline="Air India",
                origin="BLR", origin_city="Bangalore",
                destination="HYD", destination_city="Hyderabad",
                departure=_dt(2, 16, 0), arrival=_dt(2, 17, 15),
                gate="C1", terminal="T1",
                price=4500.0, seat_class="economy",
            ),
        ],
        "HYD-CCU": [
            Flight(
                flight_number="AI-542", airline="Air India",
                origin="HYD", origin_city="Hyderabad",
                destination="CCU", destination_city="Kolkata",
                departure=_dt(3, 8, 30), arrival=_dt(3, 11, 0),
                gate="C4", terminal="T1",
                price=6200.0, seat_class="economy",
            ),
            Flight(
                flight_number="UK-898", airline="Vistara",
                origin="HYD", origin_city="Hyderabad",
                destination="CCU", destination_city="Kolkata",
                departure=_dt(3, 9, 15), arrival=_dt(3, 11, 45),
                gate="B2", terminal="T2",
                price=7800.0, seat_class="premium economy",
            ),
        ],
    }


# ─── Sample Itineraries ──────────────────────────────────

def get_sample_itineraries() -> list[Itinerary]:
    flights = get_sample_flights()
    return [
        Itinerary(
            id="ITIN-001",
            traveler_name="Dinesh Kumar",
            traveler_id="T001",
            trip_name="Delhi → Mumbai → Goa Business Trip",
            segments=[
                ItinerarySegment(
                    segment_type=SegmentType.FLIGHT,
                    flight=flights[0],  # DEL→BOM
                ),
                ItinerarySegment(
                    segment_type=SegmentType.FLIGHT,
                    flight=flights[1],  # BOM→GOI
                ),
                ItinerarySegment(
                    segment_type=SegmentType.HOTEL,
                    hotel=Hotel(
                        name="Taj Fort Aguada Resort",
                        location="Sinquerim, Goa",
                        check_in=_dt(1, 14, 0),
                        check_out=_dt(3, 11, 0),
                        price_per_night=8500.0,
                        confirmation_code="TAJ-78234",
                    ),
                ),
            ],
        ),
        Itinerary(
            id="ITIN-002",
            traveler_name="Priya Sharma",
            traveler_id="T002",
            trip_name="Delhi → Bangalore → Hyderabad Tour",
            segments=[
                ItinerarySegment(
                    segment_type=SegmentType.FLIGHT,
                    flight=flights[2],  # DEL→BLR
                ),
                ItinerarySegment(
                    segment_type=SegmentType.HOTEL,
                    hotel=Hotel(
                        name="The Leela Palace",
                        location="Old Airport Rd, Bangalore",
                        check_in=_dt(2, 13, 0),
                        check_out=_dt(2, 13, 0),
                        price_per_night=12000.0,
                        confirmation_code="LEELA-4521",
                    ),
                ),
                ItinerarySegment(
                    segment_type=SegmentType.FLIGHT,
                    flight=flights[3],  # BLR→HYD
                ),
                ItinerarySegment(
                    segment_type=SegmentType.CAR_RENTAL,
                    car_rental=CarRental(
                        company="Zoomcar",
                        pickup_location="Hyderabad Airport",
                        pickup_time=_dt(2, 16, 0),
                        dropoff_time=_dt(4, 16, 0),
                        price_per_day=1500.0,
                        confirmation_code="ZC-88712",
                    ),
                ),
            ],
        ),
        Itinerary(
            id="ITIN-003",
            traveler_name="Arjun Patel",
            traveler_id="T003",
            trip_name="Hyderabad → Kolkata Quick Trip",
            segments=[
                ItinerarySegment(
                    segment_type=SegmentType.FLIGHT,
                    flight=flights[4],  # HYD→CCU
                ),
                ItinerarySegment(
                    segment_type=SegmentType.HOTEL,
                    hotel=Hotel(
                        name="ITC Royal Bengal",
                        location="JBS Haldane Ave, Kolkata",
                        check_in=_dt(3, 12, 0),
                        check_out=_dt(5, 11, 0),
                        price_per_night=9500.0,
                        confirmation_code="ITC-33190",
                    ),
                ),
            ],
        ),
    ]
