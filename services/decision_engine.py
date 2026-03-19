"""
TravelGuard AI — AI Decision Engine
Core intelligence: evaluates disruptions, scores alternatives, decides actions.
Now supports interactive rebooking (waits for passenger approval).
"""

from __future__ import annotations
import asyncio
from datetime import datetime
from models import (
    DisruptionEvent, DisruptionType, DisruptionSeverity,
    AgentActionType, RebookingOption, FlightStatus, WebSocketMessage,
)
from mock_data import TRAVELERS
from services.notification_service import notification_service
from services.itinerary_manager import itinerary_manager
from services.rebooking_engine import rebooking_engine
import config


class DecisionEngine:
    def __init__(self):
        self.disruptions_handled = 0
        self.total_saved = 0.0
        # Pending disruptions awaiting passenger response
        # key = disruption_id, value = {event, alternatives, itinerary, traveler, ...}
        self.pending_disruptions: dict[str, dict] = {}

    async def handle_disruption(self, event: DisruptionEvent):
        """Main entry point: handle a disruption event.
        Now stops before rebooking and waits for passenger approval.
        """
        step_delay = config.WEBSOCKET_STEP_DELAY

        itinerary = itinerary_manager.get(event.itinerary_id)
        if not itinerary:
            return

        segment = itinerary.segments[event.segment_index]
        if not segment.flight:
            return

        flight = segment.flight
        traveler = TRAVELERS.get(itinerary.traveler_id)
        if not traveler:
            return

        # ── Step 1: Log disruption detection ──────────────────
        severity_emoji = {
            DisruptionSeverity.LOW: "🟡",
            DisruptionSeverity.MEDIUM: "🟠",
            DisruptionSeverity.HIGH: "🔴",
            DisruptionSeverity.CRITICAL: "🚨",
        }

        await notification_service.log_action(
            action_type=AgentActionType.DISRUPTION_DETECTED,
            title=f"{severity_emoji.get(event.severity, '⚠️')} Disruption Detected",
            description=(
                f"Flight {flight.flight_number} ({flight.airline}) "
                f"{flight.origin}→{flight.destination}: {event.description}"
            ),
            details={
                "flight": flight.flight_number,
                "type": event.disruption_type.value,
                "severity": event.severity.value,
                "delay_minutes": event.delay_minutes,
                "traveler": traveler.name,
                "itinerary": itinerary.trip_name,
            },
            itinerary_id=event.itinerary_id,
            disruption_id=event.id,
        )
        await asyncio.sleep(step_delay)

        # ── Step 2: Analyze impact ────────────────────────────
        connection_risk = itinerary_manager.get_connection_risk(
            event.itinerary_id, event.segment_index, event.delay_minutes
        )

        impact_details = {
            "traveler_preferences": {
                "budget_cap": traveler.preferences.budget_cap,
                "preferred_airlines": traveler.preferences.preferred_airlines,
                "risk_tolerance": traveler.preferences.risk_tolerance.value,
            },
        }

        if connection_risk and connection_risk.get("at_risk"):
            impact_details["connection_risk"] = connection_risk
            impact_desc = (
                f"⚠️ Connecting flight {connection_risk['connecting_flight']} at risk! "
                f"Only {connection_risk['gap_minutes']}min connection gap. "
                f"Traveler: {traveler.name} (budget: ₹{traveler.preferences.budget_cap:,.0f})"
            )
        else:
            impact_desc = (
                f"Evaluating impact on {traveler.name}'s itinerary: "
                f"'{itinerary.trip_name}'. "
                f"Risk tolerance: {traveler.preferences.risk_tolerance.value}"
            )

        await notification_service.log_action(
            action_type=AgentActionType.ANALYZING_IMPACT,
            title="📊 Analyzing Impact",
            description=impact_desc,
            details=impact_details,
            itinerary_id=event.itinerary_id,
            disruption_id=event.id,
        )
        await asyncio.sleep(step_delay)

        # ── Step 3: Decide action based on severity ───────────
        should_rebook = self._should_rebook(event, connection_risk)

        if not should_rebook:
            await notification_service.log_action(
                action_type=AgentActionType.WAITING,
                title="⏳ Monitoring — No Action Needed Yet",
                description=(
                    f"Delay of {event.delay_minutes}min is below threshold. "
                    f"Continuing to monitor flight {flight.flight_number}."
                ),
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )
            return

        # ── Step 4: Search for alternatives ───────────────────
        await notification_service.log_action(
            action_type=AgentActionType.SEARCHING_ALTERNATIVES,
            title="🔎 Searching Alternative Flights",
            description=(
                f"Querying available flights on route "
                f"{flight.origin} → {flight.destination}..."
            ),
            itinerary_id=event.itinerary_id,
            disruption_id=event.id,
        )
        await asyncio.sleep(step_delay)

        alternatives = rebooking_engine.find_alternatives(
            flight, traveler.preferences
        )

        if not alternatives:
            await notification_service.log_action(
                action_type=AgentActionType.ESCALATED,
                title="🆘 No Alternatives Found — Escalating",
                description=(
                    f"No suitable alternatives found for {flight.origin}→{flight.destination}. "
                    f"Escalating to human agent for {traveler.name}."
                ),
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )
            return

        # ── Step 5: Evaluate & present options to passenger ───
        options_details = []
        for i, opt in enumerate(alternatives):
            options_details.append({
                "rank": i + 1,
                "flight": opt.flight.flight_number,
                "airline": opt.flight.airline,
                "departure": opt.flight.departure.strftime("%H:%M"),
                "arrival": opt.flight.arrival.strftime("%H:%M"),
                "price": f"₹{opt.flight.price:,.0f}",
                "price_raw": opt.flight.price,
                "score": opt.score,
                "reasons": opt.reasons,
                "price_difference": opt.price_difference,
            })

        best = alternatives[0]

        await notification_service.log_action(
            action_type=AgentActionType.EVALUATING_OPTIONS,
            title=f"⚡ Found {len(alternatives)} Alternatives — Awaiting Passenger",
            description=(
                f"Top choice: {best.flight.airline} {best.flight.flight_number} "
                f"(Score: {best.score}/100, ₹{best.flight.price:,.0f}). "
                f"Waiting for {traveler.name}'s decision..."
            ),
            details={"alternatives": options_details},
            itinerary_id=event.itinerary_id,
            disruption_id=event.id,
        )

        # ── Store as pending & send choices to passenger ──────
        self.pending_disruptions[event.id] = {
            "event": event,
            "alternatives": alternatives,
            "options_details": options_details,
            "itinerary_id": event.itinerary_id,
            "traveler_id": itinerary.traveler_id,
            "traveler": traveler,
            "flight": flight,
            "segment_index": event.segment_index,
            "timestamp": datetime.now().isoformat(),
        }

        # Send a special "disruption_choice" message to the passenger
        choice_data = {
            "disruption_id": event.id,
            "disruption_type": event.disruption_type.value,
            "severity": event.severity.value,
            "description": event.description,
            "disrupted_flight": {
                "flight_number": flight.flight_number,
                "airline": flight.airline,
                "origin": flight.origin,
                "origin_city": flight.origin_city,
                "destination": flight.destination,
                "destination_city": flight.destination_city,
            },
            "alternatives": options_details,
            "itinerary_id": event.itinerary_id,
        }

        await notification_service.send_to_passenger(
            traveler_id=itinerary.traveler_id,
            message=WebSocketMessage(
                type="disruption_choice",
                data=choice_data,
                timestamp=datetime.now(),
            ),
        )

    async def process_passenger_response(
        self,
        disruption_id: str,
        action: str,
        option_index: int,
        traveler_id: str,
    ) -> dict:
        """Process passenger's response to a pending disruption."""
        pending = self.pending_disruptions.get(disruption_id)
        if not pending:
            return {"error": "Disruption not found or already resolved"}

        if pending["traveler_id"] != traveler_id:
            return {"error": "This disruption does not belong to you"}

        event = pending["event"]
        traveler = pending["traveler"]
        flight = pending["flight"]
        step_delay = config.WEBSOCKET_STEP_DELAY

        if action == "accept_rebook":
            alternatives = pending["alternatives"]
            if option_index < 0 or option_index >= len(alternatives):
                option_index = 0
            best = alternatives[option_index]

            # ── Execute rebooking ──────────────────────────────
            await notification_service.log_action(
                action_type=AgentActionType.REBOOKING,
                title=f"🔄 Rebooking → {best.flight.airline} {best.flight.flight_number}",
                description=(
                    f"Passenger {traveler.name} accepted. Booking "
                    f"{best.flight.airline} {best.flight.flight_number} "
                    f"{best.flight.origin}→{best.flight.destination} "
                    f"dep {best.flight.departure.strftime('%H:%M')}..."
                ),
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )
            await asyncio.sleep(step_delay)

            booking = rebooking_engine.execute_rebooking(best)

            await notification_service.log_action(
                action_type=AgentActionType.REBOOKED,
                title=f"✅ Rebooked Successfully — {booking['booking_ref']}",
                description=(
                    f"Confirmed on {best.flight.airline} {best.flight.flight_number}. "
                    f"Booking ref: {booking['booking_ref']}. "
                    f"Departing {best.flight.departure.strftime('%H:%M')} "
                    f"from Terminal {best.flight.terminal}, Gate {best.flight.gate}."
                ),
                details=booking,
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )
            await asyncio.sleep(step_delay)

            # Update itinerary
            update_result = itinerary_manager.update_flight_segment(
                event.itinerary_id, event.segment_index, best.flight
            )

            cascade_info = ""
            if update_result.get("cascade_changes"):
                cascade_info = " | Cascaded: " + "; ".join(update_result["cascade_changes"])

            await notification_service.log_action(
                action_type=AgentActionType.ITINERARY_UPDATED,
                title="📋 Itinerary Updated",
                description=(
                    f"Flight segment updated for {traveler.name}.{cascade_info}"
                ),
                details=update_result,
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )

            # Track savings
            if best.price_difference < 0:
                self.total_saved += abs(best.price_difference)

            self.disruptions_handled += 1
            event.resolved = True
            del self.pending_disruptions[disruption_id]

            return {
                "status": "rebooked",
                "booking_ref": booking["booking_ref"],
                "new_flight": best.flight.flight_number,
            }

        elif action == "request_refund":
            # Log refund request
            await notification_service.log_action(
                action_type=AgentActionType.ESCALATED,
                title="💰 Refund Requested",
                description=(
                    f"{traveler.name} requested a refund for disrupted flight "
                    f"{flight.flight_number} ({flight.origin}→{flight.destination}). "
                    f"Original price: ₹{flight.price:,.0f}. Processing refund..."
                ),
                details={
                    "traveler": traveler.name,
                    "flight": flight.flight_number,
                    "refund_amount": flight.price,
                    "status": "refund_processing",
                },
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )

            event.resolved = True
            del self.pending_disruptions[disruption_id]

            return {
                "status": "refund_requested",
                "refund_amount": flight.price,
                "message": f"Refund of ₹{flight.price:,.0f} is being processed.",
            }

        elif action == "decline":
            await notification_service.log_action(
                action_type=AgentActionType.WAITING,
                title="❌ Passenger Declined Rebooking",
                description=(
                    f"{traveler.name} declined rebooking for flight {flight.flight_number}. "
                    f"No action taken. Passenger will manage independently."
                ),
                itinerary_id=event.itinerary_id,
                disruption_id=event.id,
            )

            event.resolved = True
            del self.pending_disruptions[disruption_id]

            return {"status": "declined", "message": "No action taken."}

        return {"error": "Unknown action"}

    def get_pending_for_traveler(self, traveler_id: str) -> list[dict]:
        """Get all pending disruptions for a specific traveler."""
        results = []
        for dis_id, pending in self.pending_disruptions.items():
            if pending["traveler_id"] == traveler_id:
                event = pending["event"]
                flight = pending["flight"]
                results.append({
                    "disruption_id": dis_id,
                    "disruption_type": event.disruption_type.value,
                    "severity": event.severity.value,
                    "description": event.description,
                    "disrupted_flight": {
                        "flight_number": flight.flight_number,
                        "airline": flight.airline,
                        "origin": flight.origin,
                        "origin_city": flight.origin_city,
                        "destination": flight.destination,
                        "destination_city": flight.destination_city,
                    },
                    "alternatives": pending["options_details"],
                    "itinerary_id": event.itinerary_id,
                    "timestamp": pending["timestamp"],
                })
        return results

    def _should_rebook(
        self, event: DisruptionEvent, connection_risk: dict | None
    ) -> bool:
        """Decide whether agent should offer rebooking options."""
        if event.disruption_type == DisruptionType.CANCELLATION:
            return True
        if connection_risk and connection_risk.get("at_risk"):
            return True
        if event.delay_minutes >= config.DELAY_THRESHOLD_MINUTES:
            return True
        return False


# Singleton
decision_engine = DecisionEngine()
