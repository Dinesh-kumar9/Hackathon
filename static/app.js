/**
 * TravelGuard AI — Dashboard Client
 * WebSocket real-time updates + REST API integration
 */

// ─── State ───────────────────────────────────────────────
let ws = null;
let reconnectTimer = null;
const RECONNECT_DELAY = 3000;

// ─── Init ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadItineraries();
    loadStats();
    loadActivityLog();
    connectWebSocket();

    document.getElementById('btn-reset').addEventListener('click', resetSystem);
    document.getElementById('modal-close').addEventListener('click', closeModal);
    document.getElementById('modal-overlay').addEventListener('click', (e) => {
        if (e.target.id === 'modal-overlay') closeModal();
    });

    // Refresh stats every 10s
    setInterval(loadStats, 10000);
});

// ─── WebSocket ───────────────────────────────────────────
function connectWebSocket() {
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${protocol}://${location.host}/ws`);

    ws.onopen = () => {
        console.log('[WS] Connected');
        setWsStatus(true);
        // Ping to keep alive
        setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send('ping');
            }
        }, 30000);
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === 'pong') return;
        handleRealtimeEvent(msg);
    };

    ws.onclose = () => {
        console.log('[WS] Disconnected');
        setWsStatus(false);
        reconnectTimer = setTimeout(connectWebSocket, RECONNECT_DELAY);
    };

    ws.onerror = (err) => {
        console.error('[WS] Error:', err);
        ws.close();
    };
}

function setWsStatus(connected) {
    const dot = document.querySelector('.ws-dot');
    const text = document.querySelector('#ws-status span:last-child');
    if (connected) {
        dot.classList.remove('disconnected');
        text.textContent = 'Live';
    } else {
        dot.classList.add('disconnected');
        text.textContent = 'Offline';
    }
}

// ─── Real-time Event Handler ─────────────────────────────
function handleRealtimeEvent(msg) {
    const action = msg.data;
    addActivityItem(action, true);

    // Update status pill based on event type
    const statusPill = document.getElementById('agent-status');
    const statusText = statusPill.querySelector('.status-text');

    switch (msg.type) {
        case 'disruption_detected':
            statusPill.classList.add('disruption-active');
            statusText.textContent = 'Disruption Detected — Agent Acting';
            loadItineraries();
            animateStat('stat-disruptions');
            break;
        case 'searching_alternatives':
            statusText.textContent = 'Searching Alternatives...';
            break;
        case 'evaluating_options':
            statusText.textContent = 'Evaluating Options...';
            break;
        case 'rebooking':
            statusText.textContent = 'Rebooking Flight...';
            break;
        case 'rebooked':
            statusText.textContent = 'Rebooked Successfully ✓';
            animateStat('stat-rebookings');
            break;
        case 'itinerary_updated':
            loadItineraries();
            break;
        case 'notification_sent':
            statusPill.classList.remove('disruption-active');
            statusText.textContent = 'Agent Active — Monitoring';
            loadStats();
            loadItineraries();
            break;
    }
}

// ─── Load Data ───────────────────────────────────────────
async function loadItineraries() {
    try {
        const res = await fetch('/api/itineraries');
        const itineraries = await res.json();
        renderItineraries(itineraries);
        document.getElementById('itinerary-count').textContent = itineraries.length;
    } catch (err) {
        console.error('Failed to load itineraries:', err);
    }
}

async function loadStats() {
    try {
        const res = await fetch('/api/stats');
        const stats = await res.json();
        document.getElementById('stat-active-itineraries').textContent = stats.active_itineraries;
        document.getElementById('stat-disruptions-count').textContent = stats.disruptions_detected;
        document.getElementById('stat-rebookings-count').textContent = stats.auto_rebookings;
        document.getElementById('stat-money-saved').textContent = `₹${stats.money_saved.toLocaleString('en-IN')}`;
    } catch (err) {
        console.error('Failed to load stats:', err);
    }
}

async function loadActivityLog() {
    try {
        const res = await fetch('/api/activity-log');
        const actions = await res.json();
        const feed = document.getElementById('activity-feed');

        if (actions.length === 0) {
            feed.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">🔍</div>
                    <p>Agent is monitoring flights...</p>
                    <p class="subtle">Disruptions will appear here in real-time</p>
                </div>`;
            return;
        }

        feed.innerHTML = '';
        actions.forEach(action => addActivityItem(action, false));
    } catch (err) {
        console.error('Failed to load activity log:', err);
    }
}

// ─── Render Itineraries ──────────────────────────────────
function renderItineraries(itineraries) {
    const container = document.getElementById('itineraries-list');
    container.innerHTML = '';

    itineraries.forEach(itin => {
        const card = document.createElement('div');
        card.className = 'itinerary-card';

        const hasDisruption = itin.segments.some(s => s.is_disrupted);
        const hasRebooking = itin.segments.some(s => s.original_details);
        if (hasDisruption) card.classList.add('disrupted');
        if (hasRebooking) card.classList.add('rebooked');

        card.innerHTML = `
            <div class="itin-header">
                <div>
                    <div class="itin-trip-name">${itin.trip_name}</div>
                    <div class="itin-traveler">👤 ${itin.traveler_name}</div>
                </div>
                <span class="itin-id">${itin.id}</span>
            </div>
            <div class="segment-list">
                ${itin.segments.map((seg, idx) => renderSegment(seg, idx)).join('')}
            </div>
            <div class="itin-actions">
                <button class="btn-simulate" 
                        onclick="simulateDisruption('${itin.id}')"
                        ${!hasEligibleSegment(itin) ? 'disabled title="No eligible flights"' : 'title="Trigger a random disruption"'}>
                    ⚡ Simulate Disruption
                </button>
            </div>
        `;

        container.appendChild(card);
    });
}

function hasEligibleSegment(itin) {
    return itin.segments.some(s =>
        s.segment_type === 'flight' && s.flight && !s.is_disrupted &&
        (s.flight.status === 'on_time' || s.flight.status === 'boarding')
    );
}

function renderSegment(seg, idx) {
    if (seg.segment_type === 'flight' && seg.flight) {
        return renderFlightSegment(seg);
    } else if (seg.segment_type === 'hotel' && seg.hotel) {
        return renderHotelSegment(seg);
    } else if (seg.segment_type === 'car_rental' && seg.car_rental) {
        return renderCarSegment(seg);
    }
    return '';
}

function renderFlightSegment(seg) {
    const f = seg.flight;
    const statusClass = getStatusClass(f.status);
    const statusLabel = getStatusLabel(f.status, f.delay_minutes);
    const segClass = seg.is_disrupted ? 'disrupted' : (seg.original_details ? 'rebooked' : '');

    const dep = formatTime(f.departure);
    const arr = formatTime(f.arrival);

    let rebookInfo = '';
    if (seg.original_details) {
        rebookInfo = `<div class="segment-sub" style="color: var(--accent-green);">↳ Rebooked from: ${seg.original_details}</div>`;
    }

    return `
        <div class="segment ${segClass}">
            <span class="segment-icon">✈️</span>
            <div class="segment-details">
                <div class="segment-main">${f.airline} ${f.flight_number} — ${f.origin} → ${f.destination}</div>
                <div class="segment-sub">${dep} – ${arr} · ${f.terminal ? 'T' + f.terminal : ''} ${f.gate ? 'Gate ' + f.gate : ''} · ₹${f.price.toLocaleString('en-IN')}</div>
                ${rebookInfo}
            </div>
            <span class="segment-status ${statusClass}">${statusLabel}</span>
        </div>
    `;
}

function renderHotelSegment(seg) {
    const h = seg.hotel;
    return `
        <div class="segment">
            <span class="segment-icon">🏨</span>
            <div class="segment-details">
                <div class="segment-main">${h.name}</div>
                <div class="segment-sub">${h.location} · Check-in: ${formatTime(h.check_in)} · ₹${h.price_per_night.toLocaleString('en-IN')}/night</div>
            </div>
            <span class="segment-status status-on-time">${h.confirmation_code}</span>
        </div>
    `;
}

function renderCarSegment(seg) {
    const c = seg.car_rental;
    return `
        <div class="segment">
            <span class="segment-icon">🚗</span>
            <div class="segment-details">
                <div class="segment-main">${c.company}</div>
                <div class="segment-sub">${c.pickup_location} · Pickup: ${formatTime(c.pickup_time)} · ₹${c.price_per_day.toLocaleString('en-IN')}/day</div>
            </div>
            <span class="segment-status status-on-time">${c.confirmation_code}</span>
        </div>
    `;
}

function getStatusClass(status) {
    const map = {
        on_time: 'status-on-time',
        boarding: 'status-on-time',
        departed: 'status-on-time',
        landed: 'status-on-time',
        delayed: 'status-delayed',
        cancelled: 'status-cancelled',
        diverted: 'status-cancelled',
    };
    return map[status] || 'status-on-time';
}

function getStatusLabel(status, delayMinutes) {
    if (status === 'delayed' && delayMinutes) {
        return `Delayed ${delayMinutes}m`;
    }
    return status.replace('_', ' ').toUpperCase();
}

// ─── Render Activity ─────────────────────────────────────
function addActivityItem(action, isNew) {
    const feed = document.getElementById('activity-feed');

    // Remove empty state if present
    const emptyState = feed.querySelector('.empty-state');
    if (emptyState) emptyState.remove();

    const { icon, iconClass } = getActionIcon(action.action_type);
    const timeStr = new Date(action.timestamp).toLocaleTimeString('en-IN', {
        hour: '2-digit', minute: '2-digit', second: '2-digit'
    });

    const item = document.createElement('div');
    item.className = `activity-item ${isNew ? 'highlight' : ''}`;

    const detailsId = `details-${action.id}`;
    const hasDetails = action.details && Object.keys(action.details).length > 0;

    item.innerHTML = `
        <div class="activity-icon ${iconClass}">${icon}</div>
        <div class="activity-content">
            <div class="activity-title">${action.title}</div>
            <div class="activity-desc">${action.description}</div>
            ${hasDetails ? `<button class="activity-details-toggle" onclick="toggleDetails('${detailsId}', this)">▸ Show Details</button>` : ''}
            ${hasDetails ? `<div class="activity-details-panel" id="${detailsId}">${formatDetails(action.details)}</div>` : ''}
            <div class="activity-time">${timeStr} · ${action.itinerary_id || 'System'}</div>
        </div>
    `;

    // Insert at top
    feed.insertBefore(item, feed.firstChild);

    // Keep feed size manageable
    while (feed.children.length > 100) {
        feed.removeChild(feed.lastChild);
    }
}

function getActionIcon(type) {
    const map = {
        disruption_detected: { icon: '🚨', iconClass: 'disruption' },
        analyzing_impact: { icon: '📊', iconClass: 'analyzing' },
        searching_alternatives: { icon: '🔎', iconClass: 'searching' },
        evaluating_options: { icon: '⚡', iconClass: 'evaluating' },
        rebooking: { icon: '🔄', iconClass: 'rebooking' },
        rebooked: { icon: '✅', iconClass: 'success' },
        itinerary_updated: { icon: '📋', iconClass: 'success' },
        notification_sent: { icon: '📱', iconClass: 'notification' },
        waiting: { icon: '⏳', iconClass: 'waiting' },
        escalated: { icon: '🆘', iconClass: 'error' },
        error: { icon: '❌', iconClass: 'error' },
    };
    return map[type] || { icon: '📌', iconClass: 'waiting' };
}

function toggleDetails(id, btn) {
    const panel = document.getElementById(id);
    if (panel.classList.contains('show')) {
        panel.classList.remove('show');
        btn.textContent = '▸ Show Details';
    } else {
        panel.classList.add('show');
        btn.textContent = '▾ Hide Details';
    }
}

function formatDetails(details) {
    return JSON.stringify(details, null, 2);
}

// ─── Actions ─────────────────────────────────────────────
async function simulateDisruption(itineraryId) {
    try {
        const res = await fetch(`/api/simulate-disruption?itinerary_id=${itineraryId}`, {
            method: 'POST'
        });
        const data = await res.json();

        if (!res.ok) {
            alert(data.error || 'Failed to simulate disruption');
        }
    } catch (err) {
        console.error('Simulate disruption failed:', err);
        alert('Failed to connect to server');
    }
}

async function resetSystem() {
    if (!confirm('Reset all data to initial state? This will clear all disruptions and rebookings.')) {
        return;
    }

    try {
        await fetch('/api/reset', { method: 'POST' });

        // Reset UI
        document.getElementById('activity-feed').innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">🔍</div>
                <p>Agent is monitoring flights...</p>
                <p class="subtle">Disruptions will appear here in real-time</p>
            </div>`;

        const statusPill = document.getElementById('agent-status');
        statusPill.classList.remove('disruption-active');
        statusPill.querySelector('.status-text').textContent = 'Agent Active — Monitoring';

        loadItineraries();
        loadStats();
    } catch (err) {
        console.error('Reset failed:', err);
        alert('Failed to reset system');
    }
}

// ─── Helpers ─────────────────────────────────────────────
function formatTime(isoString) {
    return new Date(isoString).toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit',
    });
}

function animateStat(statId) {
    const card = document.getElementById(statId);
    card.style.transform = 'scale(1.05)';
    card.style.borderColor = 'var(--accent-blue)';
    card.style.boxShadow = 'var(--shadow-glow)';
    setTimeout(() => {
        card.style.transform = '';
        card.style.borderColor = '';
        card.style.boxShadow = '';
    }, 1000);
}

function closeModal() {
    document.getElementById('modal-overlay').classList.remove('show');
}
