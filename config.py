"""
TravelGuard AI — Configuration
"""

APP_NAME = "TravelGuard AI"
APP_DESCRIPTION = "Autonomous AI Agent for Travel Disruption Management"
VERSION = "1.0.0"

# Disruption monitor settings
DISRUPTION_CHECK_INTERVAL = 20          # seconds between auto-disruption checks
AUTO_DISRUPTION_ENABLED = True          # auto-generate random disruptions for demo
DISRUPTION_PROBABILITY = 0.4           # 40% chance of disruption each cycle

# Decision engine settings
DELAY_THRESHOLD_MINUTES = 60           # minimum delay (min) before agent acts
CONNECTION_BUFFER_MINUTES = 90         # minimum connection time before flagging risk
MAX_ALTERNATIVES_TO_EVALUATE = 5       # max alternatives to score

# Notification settings
WEBSOCKET_STEP_DELAY = 1.5            # seconds between each agent step broadcast (visual effect)

# Scoring weights for ranking alternatives
SCORING_WEIGHTS = {
    "price": 0.30,
    "departure_time": 0.25,
    "airline_preference": 0.15,
    "duration": 0.15,
    "seat_class": 0.10,
    "layovers": 0.05,
}

# ─── Auth ─────────────────────────────────────────────────
SECRET_KEY = "travelguard-demo-secret-key-2026"

USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin",
        "name": "Airline Admin",
        "traveler_id": None,
    },
    "dinesh": {
        "password": "pass123",
        "role": "passenger",
        "name": "Dinesh Kumar",
        "traveler_id": "T001",
    },
    "priya": {
        "password": "pass123",
        "role": "passenger",
        "name": "Priya Sharma",
        "traveler_id": "T002",
    },
    "arjun": {
        "password": "pass123",
        "role": "passenger",
        "name": "Arjun Patel",
        "traveler_id": "T003",
    },
}
