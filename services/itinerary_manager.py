"""
TravelGuard AI — Itinerary Manager
Manages itineraries and handles cascade updates when segments change.
"""

from __future__ import annotations
from datetime import datetime, timedelta
from models import (
    Itinerary, ItinerarySegment, SegmentType, Flight,
)
from mock_data import get_sample_itineraries, TRAVELERS


class ItineraryManager:
    def __init__(self):
        self.itineraries: dict[str, Itinerary] = {}
        self._load_sample_data()

    def _load_sample_data(self):
        for itin in get_sample_itineraries():
            self.itineraries[itin.id] = itin

    def get_all(self) -> list[Itinerary]:
        return list(self.itineraries.values())

    def get(self, itinerary_id: str) -> Itinerary | None:
        return self.itineraries.get(itinerary_id)

    def get_flight_segments(self, itinerary_id: str) -> list[tuple[int, ItinerarySegment]]:
        """Return (index, segment) pairs for all flight segments."""
        itin = self.get(itinerary_id)
        if not itin:
            return []
        return [
            (i, seg) for i, seg in enumerate(itin.segments)
            if seg.segment_type == SegmentType.FLIGHT and not seg.is_disrupted
        ]

    def update_flight_segment(
        self,
        itinerary_id: str,
        segment_index: int,
        new_flight: Flight,
    ) -> dict:
        """Replace a flight segment with a new flight and cascade updates."""
        itin = self.get(itinerary_id)
        if not itin:
            return {"error": "Itinerary not found"}

        segment = itin.segments[segment_index]
        old_flight = segment.flight

        # Store original details
        segment.original_details = (
            f"{old_flight.flight_number} {old_flight.airline} "
            f"{old_flight.origin}→{old_flight.destination} "
            f"dep {old_flight.departure.strftime('%H:%M')}"
        )

        # Update the segment
        segment.flight = new_flight
        segment.is_disrupted = False  # resolved now

        # Cascade: adjust downstream segments
        cascade_changes = self._cascade_updates(itin, segment_index, new_flight)

        itin.updated_at = datetime.now()

        return {
            "itinerary_id": itinerary_id,
            "updated_segment": segment_index,
            "new_flight": new_flight.flight_number,
            "cascade_changes": cascade_changes,
        }

    def mark_disrupted(self, itinerary_id: str, segment_index: int):
        """Mark a segment as disrupted."""
        itin = self.get(itinerary_id)
        if itin and segment_index < len(itin.segments):
            itin.segments[segment_index].is_disrupted = True
            itin.updated_at = datetime.now()

    def _cascade_updates(
        self, itin: Itinerary, changed_index: int, new_flight: Flight
    ) -> list[str]:
        """Update downstream hotel/car segments if times shifted."""
        changes = []
        new_arrival = new_flight.arrival
        time_shift = timedelta(0)

        # Look only at the segment that was changed to determine shift
        old_seg = itin.segments[changed_index]
        if old_seg.original_details:
            # We already replaced the flight, so we can't compare directly
            # Use the new arrival to check downstream
            pass

        # Check segments after the changed one
        for i in range(changed_index + 1, len(itin.segments)):
            seg = itin.segments[i]

            if seg.segment_type == SegmentType.HOTEL and seg.hotel:
                # If hotel check-in is before new arrival, push it
                if seg.hotel.check_in < new_arrival + timedelta(hours=1):
                    old_checkin = seg.hotel.check_in.strftime("%H:%M")
                    seg.hotel.check_in = new_arrival + timedelta(hours=1)
                    new_checkin = seg.hotel.check_in.strftime("%H:%M")
                    changes.append(
                        f"Hotel '{seg.hotel.name}' check-in moved: "
                        f"{old_checkin} → {new_checkin}"
                    )

            elif seg.segment_type == SegmentType.CAR_RENTAL and seg.car_rental:
                if seg.car_rental.pickup_time < new_arrival + timedelta(minutes=45):
                    old_pickup = seg.car_rental.pickup_time.strftime("%H:%M")
                    seg.car_rental.pickup_time = new_arrival + timedelta(minutes=45)
                    new_pickup = seg.car_rental.pickup_time.strftime("%H:%M")
                    changes.append(
                        f"Car rental '{seg.car_rental.company}' pickup moved: "
                        f"{old_pickup} → {new_pickup}"
                    )

            elif seg.segment_type == SegmentType.FLIGHT and seg.flight:
                # Check connection viability
                connection_gap = (seg.flight.departure - new_arrival).total_seconds() / 60
                if connection_gap < 60:
                    changes.append(
                        f"⚠️ Tight connection: only {int(connection_gap)}min "
                        f"to catch {seg.flight.flight_number}"
                    )

        return changes

    def get_connection_risk(
        self, itinerary_id: str, segment_index: int, delay_minutes: int
    ) -> dict | None:
        """Check if a delay on one segment risks a downstream connection."""
        itin = self.get(itinerary_id)
        if not itin:
            return None

        current_seg = itin.segments[segment_index]
        if not current_seg.flight:
            return None

        delayed_arrival = current_seg.flight.arrival + timedelta(minutes=delay_minutes)

        # Check the next flight segment
        for i in range(segment_index + 1, len(itin.segments)):
            next_seg = itin.segments[i]
            if next_seg.segment_type == SegmentType.FLIGHT and next_seg.flight:
                gap_minutes = (next_seg.flight.departure - delayed_arrival).total_seconds() / 60
                if gap_minutes < 90:  # Less than 90 min connection
                    return {
                        "at_risk": True,
                        "connecting_flight": next_seg.flight.flight_number,
                        "gap_minutes": int(gap_minutes),
                        "delayed_arrival": delayed_arrival.isoformat(),
                        "connecting_departure": next_seg.flight.departure.isoformat(),
                    }
                break  # Only check the next flight

        return {"at_risk": False}


# Singleton
itinerary_manager = ItineraryManager()
