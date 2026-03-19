"""
TravelGuard AI — Disruption Monitor
Background service that detects (simulates) travel disruptions.
"""

from __future__ import annotations
import asyncio
import random
import uuid
from datetime import datetime
from models import (
    DisruptionEvent, DisruptionType, DisruptionSeverity,
    FlightStatus, SegmentType,
)
from services.itinerary_manager import itinerary_manager
from services.decision_engine import decision_engine
import config


class DisruptionMonitor:
    def __init__(self):
        self.is_running = False
        self.disruption_history: list[DisruptionEvent] = []
        self._task: asyncio.Task | None = None

    def start(self):
        """Start the background monitoring loop."""
        if not self.is_running:
            self.is_running = True
            self._task = asyncio.create_task(self._monitor_loop())

    def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()

    async def _monitor_loop(self):
        """Main loop: periodically check for disruptions."""
        while self.is_running:
            try:
                await asyncio.sleep(config.DISRUPTION_CHECK_INTERVAL)
                if config.AUTO_DISRUPTION_ENABLED:
                    await self._simulate_random_disruption()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[DisruptionMonitor] Error: {e}")
                await asyncio.sleep(5)

    async def _simulate_random_disruption(self):
        """Randomly pick an active flight and disrupt it."""
        if random.random() > config.DISRUPTION_PROBABILITY:
            return  # No disruption this cycle

        # Find eligible flight segments (not already disrupted)
        eligible = []
        for itin in itinerary_manager.get_all():
            if itin.status != "active":
                continue
            for idx, seg in enumerate(itin.segments):
                if (
                    seg.segment_type == SegmentType.FLIGHT
                    and seg.flight
                    and not seg.is_disrupted
                    and seg.flight.status == FlightStatus.ON_TIME
                ):
                    eligible.append((itin.id, idx, seg.flight))

        if not eligible:
            return

        # Pick a random flight to disrupt
        itin_id, seg_idx, flight = random.choice(eligible)
        event = self._generate_disruption(itin_id, seg_idx, flight)

        # Mark segment as disrupted
        itinerary_manager.mark_disrupted(itin_id, seg_idx)

        # Update flight status
        if event.disruption_type == DisruptionType.CANCELLATION:
            flight.status = FlightStatus.CANCELLED
        else:
            flight.status = FlightStatus.DELAYED
            flight.delay_minutes = event.delay_minutes

        self.disruption_history.append(event)

        # Hand off to decision engine
        await decision_engine.handle_disruption(event)

    def _generate_disruption(
        self, itinerary_id: str, segment_index: int, flight: Flight
    ) -> DisruptionEvent:
        """Generate a realistic disruption event."""
        disruption_type = random.choices(
            [DisruptionType.DELAY, DisruptionType.CANCELLATION],
            weights=[0.7, 0.3],  # 70% delays, 30% cancellations
        )[0]

        if disruption_type == DisruptionType.CANCELLATION:
            delay = 0
            severity = DisruptionSeverity.HIGH
            description = (
                f"Flight {flight.flight_number} has been CANCELLED "
                f"due to {random.choice(['technical issues', 'severe weather', 'crew shortage', 'air traffic control restrictions'])}"
            )
        else:
            delay = random.choice([45, 60, 90, 120, 150, 180, 240])
            if delay < 60:
                severity = DisruptionSeverity.LOW
            elif delay <= 180:
                severity = DisruptionSeverity.MEDIUM
            else:
                severity = DisruptionSeverity.HIGH

            reasons = [
                "late incoming aircraft",
                "weather conditions at origin",
                "air traffic congestion",
                "technical inspection required",
                "runway maintenance",
                "crew scheduling delay",
            ]
            description = (
                f"Flight {flight.flight_number} delayed by {delay} minutes "
                f"due to {random.choice(reasons)}"
            )

        return DisruptionEvent(
            id=f"DIS-{uuid.uuid4().hex[:8].upper()}",
            itinerary_id=itinerary_id,
            segment_index=segment_index,
            disruption_type=disruption_type,
            severity=severity,
            description=description,
            delay_minutes=delay,
            timestamp=datetime.now(),
        )

    async def trigger_manual_disruption(
        self, itinerary_id: str, segment_index: int | None = None
    ) -> DisruptionEvent | None:
        """Manually trigger a disruption for demo purposes."""
        itin = itinerary_manager.get(itinerary_id)
        if not itin:
            return None

        # Find a non-disrupted flight segment
        target_idx = segment_index
        target_flight = None

        if target_idx is not None:
            seg = itin.segments[target_idx]
            if seg.segment_type == SegmentType.FLIGHT and seg.flight:
                target_flight = seg.flight
        else:
            for idx, seg in enumerate(itin.segments):
                if (
                    seg.segment_type == SegmentType.FLIGHT
                    and seg.flight
                    and not seg.is_disrupted
                ):
                    target_idx = idx
                    target_flight = seg.flight
                    break

        if target_flight is None or target_idx is None:
            return None

        event = self._generate_disruption(itinerary_id, target_idx, target_flight)
        itinerary_manager.mark_disrupted(itinerary_id, target_idx)

        if event.disruption_type == DisruptionType.CANCELLATION:
            target_flight.status = FlightStatus.CANCELLED
        else:
            target_flight.status = FlightStatus.DELAYED
            target_flight.delay_minutes = event.delay_minutes

        self.disruption_history.append(event)

        # Process through decision engine
        await decision_engine.handle_disruption(event)

        return event


# Singleton
disruption_monitor = DisruptionMonitor()
