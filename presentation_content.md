# TravelGuard AI — IdeaVerse Hackathon 2026 Presentation Content

> **Strategy for the PPT:** Keep text to an absolute minimum. Judges scan slides in 10 seconds. Use large fonts, generous spacing, and the suggested visuals below to do the explaining for you.

---

## SLIDE 2 — TITLE PAGE
**TravelGuard AI — Autonomous Agent for Travel Disruption Management**
**Theme:** AI / Travel Tech / Real-Time Systems  
**Team Name:** *(Insert your team name)*  

*(Insert Team Members Table here)*

---

## SLIDE 3 — PROPOSED SOLUTION & INNOVATION

* **The Problem:** 68% of air travelers face stressful, manual rebooking during delays. Airlines lack proactive management.
* **The Solution:** An autonomous AI agent that detects disruptions instantly, scores alternatives, and interactively rebooks passengers.
* **The Innovation:** *"Passenger-in-the-Loop"* design. The AI computes optimal routes; the human approves with 1-click.

> 🖼️ **VISUAL TO ADD HERE:** 
> split the slide in half. 
> **Left Side (Problem):** A chaotic icon (like a delayed flight board or an angry passenger) with "2-4 Hours Manual Rebooking".
> **Right Side (Solution):** A sleek phone mockup showing the 1-click "Book This Flight" UI with "< 30 Sec AI Rebooking".

---

## SLIDE 4 — TECHNICAL APPROACH

**Core Tech Stack**
* **Backend:** Python + FastAPI (Async Microservices)
* **Real-Time:** WebSocket (Instant push alerts)
* **Frontend Client:** High-performance, ultra-low-latency PWA
* **Logic:** Predictive Rebooking Engine (XGBoost delay-cascading models)

> 🖼️ **VISUAL TO ADD HERE:** 
> Copy and paste this exact diagram (or recreate it using nice PowerPoint shapes):
```text
[ 🚨 Flight Delay Detected ] ──> [ 🧠 AI Impact & Risk Analysis ] 
                                             │
                                             v
[ ✅ Itinerary Updated ] <── [ 👤 Passenger 1-Click Approval ] <── [ ⚖️ ML Scores Alternatives ]
```

---

## SLIDE 5 — FEASIBILITY AND VIABILITY

**Feasibility:** 
Highly feasible. Architecture runs on lightweight, asynchronous Python and plugs directly into existing GDS platforms (like Amadeus/Travelport).

**Challenges & Mitigations:**
1. **API Latency:** Multi-source caching (FlightAware + OAG).
2. **Passenger Trust:** AI is "Suggest-First", not forced automation.
3. **Mass Weather Disruptions:** Horizontally scalable via RabbitMQ message queues.

> 🖼️ **VISUAL TO ADD HERE:** 
> Draw a 3-step staircase arrow pointing up:
> 1. **B2B SaaS (Agencies)**
> 2. **Airline White-Label Partnerships**
> 3. **B2C Freemium Mobile App**

---

## SLIDE 6 — IMPACT AND BENEFITS

**Revenue Model:** B2B SaaS Licensing + API micro-transaction fee per successful rebooking.

> 🖼️ **VISUAL TO ADD HERE:** 
> Don't use a list. Use a 2x2 grid of huge numbers (KPIs) to grab the judges' attention:
> 
> * ⚡ **< 30 Seconds** (Recovery Time)
> * 💰 **₹400+** (Avg. Passenger Savings)
> * 📉 **40-60% Drop** (Call Center Volume)
> * ❤️ **Zero** (Passenger Anxiety)

---

## SLIDE 7 — RESEARCH AND REFERENCES

* **IATA (2024):** Flight disruptions cost airlines $60B+ annually. *(iata.org)*
* **Eurocontrol (2024):** 68% of delayed passengers face rebooking challenges.
* **Implementation Docs:** FastAPI | WebSocket RFC 6455 | Amadeus API

> 🖼️ **VISUAL TO ADD HERE:** 
> Put a QR Code on the slide that links directly to your Live Demo or GitHub Repo!
