"""
TravelGuard AI — Rebooking Engine
Finds alternative flights and executes mock rebookings.
"""

from __future__ import annotations
from models import Flight, RebookingOption, TravelerPreferences
from mock_data import get_alternative_flights_pool
import config


class RebookingEngine:
    def __init__(self):
        self.alternatives_pool = get_alternative_flights_pool()
        self.completed_bookings: list[dict] = []

    def find_alternatives(
        self, disrupted_flight: Flight, preferences: TravelerPreferences
    ) -> list[RebookingOption]:
        """Find and score alternative flights for a disrupted route."""
        route_key = f"{disrupted_flight.origin}-{disrupted_flight.destination}"
        available = self.alternatives_pool.get(route_key, [])

        if not available:
            return []

        options = []
        for flight in available:
            score, reasons = self._score_alternative(
                flight, disrupted_flight, preferences
            )
            price_diff = flight.price - disrupted_flight.price
            options.append(RebookingOption(
                flight=flight,
                score=round(score, 1),
                reasons=reasons,
                price_difference=price_diff,
            ))

        # Sort by score descending
        options.sort(key=lambda x: x.score, reverse=True)
        return options[:config.MAX_ALTERNATIVES_TO_EVALUATE]

    def _score_alternative(
        self,
        candidate: Flight,
        disrupted: Flight,
        prefs: TravelerPreferences,
    ) -> tuple[float, list[str]]:
        """Score an alternative flight 0-100 based on traveler preferences."""
        score = 0.0
        reasons: list[str] = []
        weights = config.SCORING_WEIGHTS

        # 1. Price score (30%) – lower is better, cap at budget
        if candidate.price <= prefs.budget_cap:
            price_ratio = 1.0 - (candidate.price / prefs.budget_cap)
            price_score = price_ratio * 100
            score += price_score * weights["price"]
            if candidate.price < disrupted.price:
                reasons.append(f"💰 Saves ₹{disrupted.price - candidate.price:.0f}")
            elif candidate.price <= disrupted.price * 1.1:
                reasons.append("💰 Similar price")
        else:
            reasons.append(f"⚠️ Over budget by ₹{candidate.price - prefs.budget_cap:.0f}")
            score += 0  # Over budget gets zero price score

        # 2. Departure time score (25%) – closer to original is better
        time_diff = abs((candidate.departure - disrupted.departure).total_seconds()) / 3600
        if time_diff <= 1:
            time_score = 100
            reasons.append("🕐 Departs within 1h of original")
        elif time_diff <= 3:
            time_score = 70
            reasons.append(f"🕐 Departs {time_diff:.1f}h from original")
        elif time_diff <= 6:
            time_score = 40
        else:
            time_score = 10
        score += time_score * weights["departure_time"]

        # 3. Airline preference score (15%)
        if candidate.airline in prefs.preferred_airlines:
            score += 100 * weights["airline_preference"]
            reasons.append(f"✈️ Preferred airline: {candidate.airline}")
        else:
            score += 40 * weights["airline_preference"]

        # 4. Flight duration score (15%) – shorter is better
        candidate_duration = (candidate.arrival - candidate.departure).total_seconds() / 3600
        original_duration = (disrupted.arrival - disrupted.departure).total_seconds() / 3600
        if candidate_duration <= original_duration * 1.1:
            score += 100 * weights["duration"]
            reasons.append("⏱️ Similar or shorter duration")
        elif candidate_duration <= original_duration * 1.5:
            score += 60 * weights["duration"]
        else:
            score += 20 * weights["duration"]

        # 5. Seat class score (10%)
        if candidate.seat_class == disrupted.seat_class:
            score += 80 * weights["seat_class"]
        elif candidate.seat_class in ("premium economy", "business"):
            score += 100 * weights["seat_class"]
            reasons.append(f"⬆️ Upgrade: {candidate.seat_class}")
        else:
            score += 50 * weights["seat_class"]

        # 6. Base layover score (5%) – direct flights score high
        score += 80 * weights["layovers"]  # all mock flights are direct

        return score, reasons

    def execute_rebooking(self, option: RebookingOption) -> dict:
        """Execute a mock rebooking."""
        booking = {
            "booking_ref": f"TG-{len(self.completed_bookings) + 1001}",
            "flight_number": option.flight.flight_number,
            "airline": option.flight.airline,
            "route": f"{option.flight.origin} → {option.flight.destination}",
            "departure": option.flight.departure.isoformat(),
            "arrival": option.flight.arrival.isoformat(),
            "price": option.flight.price,
            "status": "confirmed",
            "score": option.score,
        }
        self.completed_bookings.append(booking)
        return booking

    def get_booking_history(self) -> list[dict]:
        return list(reversed(self.completed_bookings))


# Singleton
rebooking_engine = RebookingEngine()
