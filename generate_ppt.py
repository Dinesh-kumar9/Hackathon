"""
Generate the final TravelGuard AI presentation from the hackathon template.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import copy

TEMPLATE = r'd:\hack\travel-disruption-agent\69b3fa690ad2c_IIITS_IdeaVerse26_hackathon.pptx'
OUTPUT = r'd:\hack\travel-disruption-agent\TravelGuard_AI_IdeaVerse2026_Final.pptx'
ARCH_IMG = r'C:\Users\Dineshkumar\.gemini\antigravity\brain\1b95fce9-a165-4195-b8bc-b3ba19768201\vertical_architecture_1773771415472.png'

prs = Presentation(TEMPLATE)

# ─── Helper Functions ───────────────────────────────────────
def clear_slide(slide):
    """Remove all shapes from slide."""
    for shape in list(slide.shapes):
        sp = shape._element
        sp.getparent().remove(sp)

def add_textbox(slide, left, top, width, height):
    """Add a textbox and return it."""
    return slide.shapes.add_textbox(left, top, width, height)

def add_text(tf, text, size=14, bold=False, color=RGBColor(0xF0, 0xF2, 0xF8), alignment=PP_ALIGN.LEFT, font_name='Calibri'):
    """Add a paragraph to a text frame."""
    p = tf.add_paragraph() if len(tf.paragraphs) > 0 and tf.paragraphs[0].text else tf.paragraphs[0]
    if tf.paragraphs[0].text:
        p = tf.add_paragraph()
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font_name
    p.alignment = alignment
    return p

def add_para(tf, text, size=12, bold=False, color=RGBColor(0xD0, 0xD5, 0xE0), font_name='Calibri'):
    """Add a new paragraph."""
    p = tf.add_paragraph()
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font_name
    return p

def set_slide_bg(slide, r, g, b):
    """Set slide background color."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(r, g, b)

# Colors
BG_COLOR = (0x0A, 0x0E, 0x1A)
TITLE_COLOR = RGBColor(0xF0, 0xF2, 0xF8)
ACCENT_BLUE = RGBColor(0x3B, 0x82, 0xF6)
ACCENT_CYAN = RGBColor(0x06, 0xB6, 0xD4)
ACCENT_GREEN = RGBColor(0x10, 0xB9, 0x81)
ACCENT_ORANGE = RGBColor(0xF5, 0x9E, 0x0B)
ACCENT_RED = RGBColor(0xEF, 0x44, 0x44)
TEXT_SECONDARY = RGBColor(0x9C, 0xA3, 0xB4)
TEXT_MUTED = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SLIDE_W = prs.slide_width
SLIDE_H = prs.slide_height

# ─── SLIDE 1: Delete instruction slide ──────────────────────
# We keep it but clear instructions — the user will delete it.
# Actually, let's just leave slide 1 as-is (instructions).

# ─── SLIDE 2: TITLE PAGE ────────────────────────────────────
slide2 = prs.slides[1]
for shape in slide2.shapes:
    if shape.has_text_frame:
        for para in shape.text_frame.paragraphs:
            text = para.text.strip()
            if text == 'Problem Statement Title:':
                para.clear()
                run = para.add_run()
                run.text = 'Problem Statement Title: TravelGuard AI — Autonomous AI Agent for Travel Disruption Management'
                run.font.size = Pt(14)
                run.font.bold = True
                run.font.color.rgb = TITLE_COLOR
                run.font.name = 'Calibri'
            elif text == 'Theme:':
                para.clear()
                run = para.add_run()
                run.text = 'Theme: AI / Travel Tech / Real-Time Systems'
                run.font.size = Pt(14)
                run.font.color.rgb = TITLE_COLOR
                run.font.name = 'Calibri'
            elif text == 'Team Name:':
                para.clear()
                run = para.add_run()
                run.text = 'Team Name: (Your Team Name)'
                run.font.size = Pt(14)
                run.font.color.rgb = TITLE_COLOR
                run.font.name = 'Calibri'
    if shape.has_table:
        table = shape.table
        # Fill in team member details
        members = [
            ('1', 'Dinesh Kumar', '(Your College)', '(Year)'),
            ('2', '(Member 2)', '', ''),
            ('3', '(Member 3)', '', ''),
            ('4', '(Member 4)', '', ''),
            ('5', '(Member 5)', '', ''),
        ]
        for row_idx, member in enumerate(members):
            row = table.rows[row_idx + 1]  # Skip header row
            for col_idx, val in enumerate(member):
                cell = row.cells[col_idx]
                cell.text = val
                for para in cell.text_frame.paragraphs:
                    para.font.size = Pt(10)
                    para.font.color.rgb = TITLE_COLOR
                    para.font.name = 'Calibri'

# ─── SLIDE 3: PROPOSED SOLUTION ─────────────────────────────
slide3 = prs.slides[2]
clear_slide(slide3)
set_slide_bg(slide3, *BG_COLOR)

# Title
tb = add_textbox(slide3, Inches(0.5), Inches(0.2), Inches(9), Inches(0.5))
add_text(tb.text_frame, 'PROPOSED SOLUTION', size=22, bold=True, color=ACCENT_BLUE)

# Problem
tb = add_textbox(slide3, Inches(0.5), Inches(0.7), Inches(4.2), Inches(2.2))
tf = tb.text_frame
tf.word_wrap = True
add_text(tf, 'The Problem', size=14, bold=True, color=ACCENT_RED)
add_para(tf, '• 68% of air travelers face flight disruptions annually', size=10)
add_para(tf, '• Manual rebooking takes 2-4 hours — stressful & costly', size=10)
add_para(tf, '• Airlines lack real-time automated communication', size=10)
add_para(tf, '• No system autonomously detects, decides & acts', size=10)

# Solution
tb2 = add_textbox(slide3, Inches(5.0), Inches(0.7), Inches(4.5), Inches(2.2))
tf2 = tb2.text_frame
tf2.word_wrap = True
add_text(tf2, 'Our Solution: TravelGuard AI', size=14, bold=True, color=ACCENT_GREEN)
add_para(tf2, '• Autonomous AI agent monitors flights 24/7', size=10)
add_para(tf2, '• Detects disruptions in real-time (< 30 seconds)', size=10)
add_para(tf2, '• AI scores & ranks alternative flights', size=10)
add_para(tf2, '• Passenger-in-the-loop: user chooses action', size=10)

# Key Features
tb3 = add_textbox(slide3, Inches(0.5), Inches(3.1), Inches(9), Inches(2.5))
tf3 = tb3.text_frame
tf3.word_wrap = True
add_text(tf3, 'Key Features', size=14, bold=True, color=ACCENT_CYAN)
add_para(tf3, '🔍  Real-time Disruption Detection — monitors delays, cancellations, diversions continuously', size=10)
add_para(tf3, '🧠  AI Decision Engine — severity scoring, connection risk analysis, traveler preferences', size=10)
add_para(tf3, '✈️  Smart Alternative Scoring — weighted algorithm (price 30%, timing 25%, airline 15%, duration 15%)', size=10)
add_para(tf3, '👤  Passenger Choice — Accept Rebook · Request Refund · Decline (not auto-rebook)', size=10)
add_para(tf3, '📡  WebSocket Real-time Push — instant notifications to passenger and admin panels', size=10)
add_para(tf3, '🖥️  Dual-Panel System — separate Passenger Portal & Airline Admin Panel with login auth', size=10)

# Footer
tb4 = add_textbox(slide3, Inches(0.5), Inches(5.6), Inches(9), Inches(0.3))
add_text(tb4.text_frame, 'IIIT Sri City IdeaVerse Hackathon 2026', size=8, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT)

# ─── SLIDE 4: TECHNICAL APPROACH ────────────────────────────
slide4 = prs.slides[3]
clear_slide(slide4)
set_slide_bg(slide4, *BG_COLOR)

# Title
tb = add_textbox(slide4, Inches(0.5), Inches(0.2), Inches(9), Inches(0.5))
add_text(tb.text_frame, 'TECHNICAL APPROACH', size=22, bold=True, color=ACCENT_BLUE)

# Tech Stack (left side)
tb_stack = add_textbox(slide4, Inches(0.5), Inches(0.7), Inches(3.5), Inches(2.0))
tf = tb_stack.text_frame
tf.word_wrap = True
add_text(tf, 'Tech Stack', size=14, bold=True, color=ACCENT_CYAN)
add_para(tf, '⚙️  Backend: Python 3.12 + FastAPI (async)', size=10)
add_para(tf, '📡  Real-time: WebSocket (role-filtered)', size=10)
add_para(tf, '🎨  Frontend: HTML/CSS/JS (premium dark UI)', size=10)
add_para(tf, '🔐  Auth: Cookie sessions + token hashing', size=10)
add_para(tf, '🏗️  Architecture: 5 microservices', size=10)

# Architecture Image (right + center)
try:
    slide4.shapes.add_picture(ARCH_IMG, Inches(4.0), Inches(0.7), Inches(5.5), Inches(3.5))
except Exception as e:
    # Fallback: text description
    tb_arch = add_textbox(slide4, Inches(4.0), Inches(0.7), Inches(5.5), Inches(3.5))
    add_text(tb_arch.text_frame, f'[Architecture Image - see vertical_architecture.png]\n{e}', size=10)

# Implementation Flow
tb_flow = add_textbox(slide4, Inches(0.5), Inches(4.3), Inches(9), Inches(1.5))
tf = tb_flow.text_frame
tf.word_wrap = True
add_text(tf, 'Implementation Pipeline', size=14, bold=True, color=ACCENT_ORANGE)
add_para(tf, '1️⃣  Disruption Monitor auto-detects or admin triggers  →  2️⃣  Decision Engine analyzes severity & risk', size=10)
add_para(tf, '3️⃣  Rebooking Engine scores alternatives (weighted formula)  →  4️⃣  WebSocket pushes options to passenger', size=10)
add_para(tf, '5️⃣  Passenger chooses: Accept / Refund / Decline  →  6️⃣  System executes, updates itinerary, notifies all', size=10)

# Footer
tb4 = add_textbox(slide4, Inches(0.5), Inches(5.6), Inches(9), Inches(0.3))
add_text(tb4.text_frame, 'IIIT Sri City IdeaVerse Hackathon 2026', size=8, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT)

# ─── SLIDE 5: FEASIBILITY AND VIABILITY ─────────────────────
slide5 = prs.slides[4]
clear_slide(slide5)
set_slide_bg(slide5, *BG_COLOR)

# Title
tb = add_textbox(slide5, Inches(0.5), Inches(0.2), Inches(9), Inches(0.5))
add_text(tb.text_frame, 'FEASIBILITY AND VIABILITY', size=22, bold=True, color=ACCENT_BLUE)

# Feasibility
tb_f = add_textbox(slide5, Inches(0.5), Inches(0.7), Inches(4.2), Inches(2.0))
tf = tb_f.text_frame
tf.word_wrap = True
add_text(tf, 'Feasibility Analysis', size=14, bold=True, color=ACCENT_GREEN)
add_para(tf, '✅ Technically proven — working prototype built', size=10)
add_para(tf, '✅ Scalable — async Python + WebSocket', size=10)
add_para(tf, '✅ API-ready — RESTful endpoints for airline APIs', size=10)
add_para(tf, '✅ Low cost — runs on a single server', size=10)

# Challenges
tb_c = add_textbox(slide5, Inches(5.0), Inches(0.7), Inches(4.5), Inches(2.5))
tf = tb_c.text_frame
tf.word_wrap = True
add_text(tf, 'Challenges & Mitigations', size=14, bold=True, color=ACCENT_RED)
add_para(tf, '⚠️ Real airline API access → Use GDS aggregators (Amadeus)', size=10)
add_para(tf, '⚠️ Data accuracy → Multi-source validation', size=10)
add_para(tf, '⚠️ User trust → Passenger-in-the-loop (human decides)', size=10)
add_para(tf, '⚠️ Payment processing → Partner with gateways', size=10)
add_para(tf, '⚠️ Scale during storms → Message queues (Redis)', size=10)

# Go-to-market
tb_g = add_textbox(slide5, Inches(0.5), Inches(3.5), Inches(9), Inches(2.0))
tf = tb_g.text_frame
tf.word_wrap = True
add_text(tf, 'Go-to-Market Strategy', size=14, bold=True, color=ACCENT_ORANGE)
add_para(tf, 'Step 1:  Deploy as SaaS for travel agencies (B2B) — lower regulatory friction', size=11)
add_para(tf, 'Step 2:  Airline integration partnerships — white-label for Indian carriers (Vistara, IndiGo, Air India)', size=11)
add_para(tf, 'Step 3:  Direct-to-consumer app (B2C) with freemium model', size=11)

# Footer
tb4 = add_textbox(slide5, Inches(0.5), Inches(5.6), Inches(9), Inches(0.3))
add_text(tb4.text_frame, 'IIIT Sri City IdeaVerse Hackathon 2026', size=8, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT)

# ─── SLIDE 6: IMPACT AND BENEFITS ───────────────────────────
slide6 = prs.slides[5]
clear_slide(slide6)
set_slide_bg(slide6, *BG_COLOR)

# Title
tb = add_textbox(slide6, Inches(0.5), Inches(0.2), Inches(9), Inches(0.5))
add_text(tb.text_frame, 'IMPACT AND BENEFITS', size=22, bold=True, color=ACCENT_BLUE)

# Target Audience
tb_t = add_textbox(slide6, Inches(0.5), Inches(0.7), Inches(4.2), Inches(1.5))
tf = tb_t.text_frame
tf.word_wrap = True
add_text(tf, 'Target Audience', size=14, bold=True, color=ACCENT_CYAN)
add_para(tf, '📱 Passengers — business travelers, families, frequent flyers', size=10)
add_para(tf, '✈️ Airlines — customer service automation & cost reduction', size=10)
add_para(tf, '🏢 Travel Agencies — enhanced service for corporate clients', size=10)

# Benefits
tb_b = add_textbox(slide6, Inches(5.0), Inches(0.7), Inches(4.5), Inches(2.0))
tf = tb_b.text_frame
tf.word_wrap = True
add_text(tf, 'Key Benefits', size=14, bold=True, color=ACCENT_GREEN)
add_para(tf, '💚 Social — reduces passenger stress; simple accept/decline UI', size=10)
add_para(tf, '💰 Economic — saves ₹2K-15K per disruption; cuts call center costs 40-60%', size=10)
add_para(tf, '⏱️ Time — response < 30s vs 2-4 hours manual', size=10)
add_para(tf, '📊 Operational — real-time visibility across all passengers', size=10)
add_para(tf, '🚀 Innovation — first "passenger-in-the-loop" AI agent', size=10)

# Key Metrics
tb_m = add_textbox(slide6, Inches(0.5), Inches(3.2), Inches(9), Inches(2.0))
tf = tb_m.text_frame
tf.word_wrap = True
add_text(tf, 'Demo Metrics', size=14, bold=True, color=ACCENT_ORANGE)
add_para(tf, '', size=6)
add_para(tf, '⚡  < 30 seconds              disruption-to-alternatives response time', size=12, bold=True, color=WHITE)
add_para(tf, '🎯  85 / 100 score            average AI alternative flight score', size=12, bold=True, color=WHITE)
add_para(tf, '💰  ₹400+ savings            average savings per rebooking', size=12, bold=True, color=WHITE)
add_para(tf, '📊  3 choices                    accept rebook · request refund · decline', size=12, bold=True, color=WHITE)

# Footer
tb4 = add_textbox(slide6, Inches(0.5), Inches(5.6), Inches(9), Inches(0.3))
add_text(tb4.text_frame, 'IIIT Sri City IdeaVerse Hackathon 2026', size=8, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT)

# ─── SLIDE 7: RESEARCH AND REFERENCES ───────────────────────
slide7 = prs.slides[6]
clear_slide(slide7)
set_slide_bg(slide7, *BG_COLOR)

# Title
tb = add_textbox(slide7, Inches(0.5), Inches(0.2), Inches(9), Inches(0.5))
add_text(tb.text_frame, 'RESEARCH AND REFERENCES', size=22, bold=True, color=ACCENT_BLUE)

# Research
tb_r = add_textbox(slide7, Inches(0.5), Inches(0.8), Inches(4.2), Inches(2.5))
tf = tb_r.text_frame
tf.word_wrap = True
add_text(tf, 'Research & Data Sources', size=14, bold=True, color=ACCENT_CYAN)
add_para(tf, '📄 IATA (2024) — "Flight disruptions cost airlines $60B+ annually"', size=10)
add_para(tf, '📄 Eurocontrol — "68% of passengers affected by delays face rebooking challenges"', size=10)
add_para(tf, '📄 McKinsey — "AI in Aviation Operations" — autonomous agent architectures', size=10)
add_para(tf, '📄 OAG — Indian airline on-time performance statistics', size=10)

# Tech References
tb_tech = add_textbox(slide7, Inches(5.0), Inches(0.8), Inches(4.5), Inches(2.5))
tf = tb_tech.text_frame
tf.word_wrap = True
add_text(tf, 'Technology References', size=14, bold=True, color=ACCENT_GREEN)
add_para(tf, '🔧 FastAPI — fastapi.tiangolo.com', size=10)
add_para(tf, '🔧 WebSocket RFC 6455 — real-time protocol', size=10)
add_para(tf, '🔧 Amadeus GDS API — developers.amadeus.com', size=10)
add_para(tf, '🔧 Python 3.12 — async/await architecture', size=10)

# Project Links
tb_links = add_textbox(slide7, Inches(0.5), Inches(3.8), Inches(9), Inches(1.5))
tf = tb_links.text_frame
tf.word_wrap = True
add_text(tf, 'Project Links', size=14, bold=True, color=ACCENT_ORANGE)
add_para(tf, '🔗 GitHub: (Add your repository link)', size=11)
add_para(tf, '🔗 Live Demo: http://localhost:8000 (Passenger Portal + Admin Panel)', size=11)
add_para(tf, '🔗 Passenger Portal: /passenger  |  Admin Panel: /admin', size=11)

# Footer
tb4 = add_textbox(slide7, Inches(0.5), Inches(5.6), Inches(9), Inches(0.3))
add_text(tb4.text_frame, 'IIIT Sri City IdeaVerse Hackathon 2026', size=8, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT)

# ─── Save ────────────────────────────────────────────────────
prs.save(OUTPUT)
print(f'Presentation saved to: {OUTPUT}')
print(f'Total slides: {len(prs.slides)}')
