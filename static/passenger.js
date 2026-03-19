/**
 * TravelGuard AI — Passenger Portal Client
 * Handles auth, itinerary display, and interactive disruption responses.
 */

// ─── State ───────────────────────────────────────────────
let ws = null;
let reconnectTimer = null;
let currentUser = null;
let notifCount = 0;
const RECONNECT_DELAY = 3000;

// ─── Init ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('btn-logout').addEventListener('click', handleLogout);
});

// ─── Auth ────────────────────────────────────────────────
async function checkAuth() {
    try {
        const res = await fetch('/api/me');
        const data = await res.json();
        if (data.authenticated && data.role === 'passenger') {
            currentUser = data;
            showDashboard(data);
        } else {
            showLogin();
        }
    } catch {
        showLogin();
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    const errorEl = document.getElementById('login-error');
    errorEl.textContent = '';

    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });
        const data = await res.json();

        if (!res.ok) {
            errorEl.textContent = data.error || 'Login failed';
            return;
        }

        if (data.role !== 'passenger') {
            errorEl.textContent = 'This portal is for passengers only. Use /admin for airline access.';
            await fetch('/api/logout', { method: 'POST' });
            return;
        }

        currentUser = data;
        showDashboard(data);
    } catch {
        errorEl.textContent = 'Connection failed. Is the server running?';
    }
}

async function handleLogout() {
    await fetch('/api/logout', { method: 'POST' });
    if (ws) ws.close();
    currentUser = null;
    showLogin();
}

function showLogin() {
    document.getElementById('login-overlay').classList.add('show');
    document.getElementById('dashboard').classList.add('hidden');
    document.getElementById('disruption-modal-overlay').classList.remove('show');
}

function showDashboard(user) {
    document.getElementById('login-overlay').classList.remove('show');
    document.getElementById('dashboard').classList.remove('hidden');
    document.getElementById('user-badge').textContent = `👤 ${user.name}`;

    // Welcome banner
    const firstName = user.name.split(' ')[0];
    document.getElementById('welcome-name').textContent = `Welcome back, ${firstName}! 👋`;

    loadMyItineraries();
    loadPendingDisruptions();
    connectWebSocket();
}

// ─── WebSocket ───────────────────────────────────────────
function connectWebSocket() {
    if (ws && ws.readyState === WebSocket.OPEN) return;

    const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${protocol}://${location.host}/ws`);

    ws.onopen = () => {
        setWsStatus(true);
        setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) ws.send('ping');
        }, 30000);
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === 'pong') return;
        handlePassengerEvent(msg);
    };

    ws.onclose = () => {
        setWsStatus(false);
        reconnectTimer = setTimeout(connectWebSocket, RECONNECT_DELAY);
    };

    ws.onerror = () => ws.close();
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

// ─── Handle Passenger Events ─────────────────────────────
function handlePassengerEvent(msg) {
    const statusPill = document.getElementById('agent-status');
    const statusText = statusPill.querySelector('.status-text');

    if (msg.type === 'disruption_choice') {
        // Show the disruption choice modal!
        statusPill.classList.add('disruption-active');
        statusText.textContent = '⚠️ Disruption — Action Required';
        showDisruptionChoice(msg.data);
        addNotification('⚠️ Flight Disruption', msg.data.description, 'disruption');
        loadMyItineraries();
        return;
    }

    // Handle other broadcast events
    if (msg.data) {
        const action = msg.data;
        switch (msg.type) {
            case 'disruption_detected':
                statusPill.classList.add('disruption-active');
                statusText.textContent = '⚠️ Disruption Detected';
                addNotification('🚨 Disruption Detected', action.description, 'disruption');
                loadMyItineraries();
                break;
            case 'rebooked':
                statusPill.classList.remove('disruption-active');
                statusText.textContent = 'Flight Rebooked ✓';
                addNotification('✅ Rebooked', action.description, 'success');
                loadMyItineraries();
                setTimeout(() => {
                    statusText.textContent = 'All Flights On Track';
                }, 5000);
                break;
            case 'itinerary_updated':
                addNotification('📋 Itinerary Updated', action.description, 'info');
                loadMyItineraries();
                break;
            case 'waiting':
            case 'escalated':
                addNotification(action.title, action.description, msg.type === 'escalated' ? 'disruption' : 'info');
                statusPill.classList.remove('disruption-active');
                statusText.textContent = 'All Flights On Track';
                break;
        }
    }
}

// ─── Load Data ───────────────────────────────────────────
async function loadMyItineraries() {
    try {
        const res = await fetch('/api/my-itineraries');
        if (res.status === 401) { showLogin(); return; }
        const itineraries = await res.json();
        renderMyItineraries(itineraries);
        document.getElementById('itinerary-count').textContent = itineraries.length;

        // Update mini-stats in welcome banner
        const totalFlights = itineraries.reduce((sum, itin) =>
            sum + itin.segments.filter(s => s.segment_type === 'flight').length, 0);
        const hasDisruption = itineraries.some(itin => itin.segments.some(s => s.is_disrupted));
        document.getElementById('stat-flights').textContent = totalFlights;
        document.getElementById('stat-trips').textContent = itineraries.length;
        const statusEl = document.getElementById('stat-status');
        statusEl.textContent = hasDisruption ? '⚠️' : '✓';
        statusEl.className = 'mini-stat-value ' + (hasDisruption ? '' : 'status-good');
    } catch (err) {
        console.error('Failed to load itineraries:', err);
    }
}

async function loadPendingDisruptions() {
    try {
        const res = await fetch('/api/my-pending-disruptions');
        if (res.status === 401) return;
        const pending = await res.json();
        if (pending.length > 0) {
            // Show the first pending disruption
            showDisruptionChoice(pending[0]);
        }
    } catch (err) {
        console.error('Failed to load pending disruptions:', err);
    }
}

// ─── Render Itineraries ──────────────────────────────────
function renderMyItineraries(itineraries) {
    const container = document.getElementById('itineraries-list');
    container.innerHTML = '';

    if (itineraries.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">✈️</div>
                <p>No itineraries found</p>
            </div>`;
        return;
    }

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
                    <div class="itin-traveler-id">${itin.id}</div>
                </div>
                <span class="itin-status ${hasDisruption ? 'disrupted-tag' : (hasRebooking ? 'rebooked-tag' : 'active-tag')}">
                    ${hasDisruption ? '⚠️ Disrupted' : (hasRebooking ? '✅ Rebooked' : '✈️ Active')}
                </span>
            </div>
            <div class="segment-list">
                ${itin.segments.map(seg => renderSegment(seg)).join('')}
            </div>
        `;

        container.appendChild(card);
    });
}

function renderSegment(seg) {
    if (seg.segment_type === 'flight' && seg.flight) return renderFlightSegment(seg);
    if (seg.segment_type === 'hotel' && seg.hotel) return renderHotelSegment(seg);
    if (seg.segment_type === 'car_rental' && seg.car_rental) return renderCarSegment(seg);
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
        on_time: 'status-on-time', boarding: 'status-on-time',
        departed: 'status-on-time', landed: 'status-on-time',
        delayed: 'status-delayed', cancelled: 'status-cancelled',
        diverted: 'status-cancelled',
    };
    return map[status] || 'status-on-time';
}

function getStatusLabel(status, delayMinutes) {
    if (status === 'delayed' && delayMinutes) return `Delayed ${delayMinutes}m`;
    return status.replace('_', ' ').toUpperCase();
}

// ─── Disruption Choice Modal ─────────────────────────────
function showDisruptionChoice(data) {
    const overlay = document.getElementById('disruption-modal-overlay');
    const body = document.getElementById('disruption-modal-body');

    const flight = data.disrupted_flight;
    const alternatives = data.alternatives || [];
    const sevClass = data.severity === 'high' || data.severity === 'critical' ? 'severity-high' : 'severity-medium';

    let altHTML = '';
    alternatives.forEach((alt, idx) => {
        const priceDiff = alt.price_difference;
        let priceTag = '';
        if (priceDiff > 0) priceTag = `<span class="price-more">+₹${priceDiff.toLocaleString('en-IN')}</span>`;
        else if (priceDiff < 0) priceTag = `<span class="price-less">Save ₹${Math.abs(priceDiff).toLocaleString('en-IN')}</span>`;
        else priceTag = `<span class="price-same">Same price</span>`;

        altHTML += `
            <div class="alt-option ${idx === 0 ? 'recommended' : ''}" data-index="${idx}">
                ${idx === 0 ? '<span class="recommended-tag">⭐ Recommended</span>' : ''}
                <div class="alt-main">
                    <strong>${alt.airline} ${alt.flight}</strong>
                    <span class="alt-score">Score: ${alt.score}/100</span>
                </div>
                <div class="alt-details">
                    🕐 ${alt.departure} — ${alt.arrival} · ${alt.price} ${priceTag}
                </div>
                <div class="alt-reasons">${alt.reasons.map(r => `<span class="reason-tag">${r}</span>`).join(' ')}</div>
                <button class="btn btn-primary alt-select-btn" onclick="respondDisruption('${data.disruption_id}', 'accept_rebook', ${idx})">
                    ✅ Book This Flight
                </button>
            </div>
        `;
    });

    body.innerHTML = `
        <div class="disruption-alert ${sevClass}">
            <div class="disruption-alert-icon">🚨</div>
            <div>
                <div class="disruption-alert-title">${data.description}</div>
                <div class="disruption-alert-route">${flight.airline} ${flight.flight_number} · ${flight.origin_city} → ${flight.destination_city}</div>
            </div>
        </div>

        <h4 class="alt-section-title">Alternative Flights Available</h4>
        <div class="alt-options-list">
            ${altHTML || '<p class="no-alternatives">No alternatives available</p>'}
        </div>

        <div class="disruption-actions-bar">
            <button class="btn btn-refund" onclick="respondDisruption('${data.disruption_id}', 'request_refund', 0)">
                💰 Request Refund
            </button>
            <button class="btn btn-decline" onclick="respondDisruption('${data.disruption_id}', 'decline', 0)">
                ❌ Decline — I'll Manage
            </button>
        </div>
    `;

    overlay.classList.add('show');
}

async function respondDisruption(disruptionId, action, optionIndex) {
    const overlay = document.getElementById('disruption-modal-overlay');

    // Disable all buttons in modal during request
    overlay.querySelectorAll('button').forEach(b => b.disabled = true);

    try {
        const res = await fetch('/api/respond-disruption', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                disruption_id: disruptionId,
                action: action,
                option_index: optionIndex,
            }),
        });

        const data = await res.json();

        if (!res.ok) {
            let errMsg = 'Failed to process your response';
            if (data.error) errMsg = data.error;
            else if (data.detail) errMsg = (typeof data.detail === 'string') ? data.detail : JSON.stringify(data.detail);
            else errMsg = JSON.stringify(data);
            
            addNotification('❌ Error', errMsg, 'disruption');
            // If disruption was already resolved, close the modal
            if (errMsg.includes('already resolved') || errMsg.includes('not found')) {
                overlay.classList.remove('show');
                loadMyItineraries();
                const statusPill = document.getElementById('agent-status');
                statusPill.classList.remove('disruption-active');
                statusPill.querySelector('.status-text').textContent = 'All Flights On Track';
            } else {
                overlay.querySelectorAll('button').forEach(b => b.disabled = false);
            }
            return;
        }

        // Show success feedback
        let feedbackMsg = '';
        let feedbackType = 'success';
        if (action === 'accept_rebook') {
            feedbackMsg = `✅ Rebooked! Booking ref: ${data.booking_ref}. New flight: ${data.new_flight}`;
        } else if (action === 'request_refund') {
            feedbackMsg = `💰 ${data.message}`;
            feedbackType = 'info';
        } else {
            feedbackMsg = `❌ ${data.message}`;
            feedbackType = 'info';
        }

        addNotification(feedbackMsg.split(' ').slice(0, 2).join(' '), feedbackMsg, feedbackType);

        // Close modal & refresh
        overlay.classList.remove('show');
        loadMyItineraries();

        const statusPill = document.getElementById('agent-status');
        statusPill.classList.remove('disruption-active');
        statusPill.querySelector('.status-text').textContent = 'All Flights On Track';

    } catch {
        addNotification('❌ Connection Failed', 'Could not reach the server. Please try again.', 'disruption');
        overlay.querySelectorAll('button').forEach(b => b.disabled = false);
    }
}

// ─── Notifications Feed ──────────────────────────────────
function addNotification(title, description, type = 'info') {
    const feed = document.getElementById('passenger-notif-feed');
    const emptyState = feed.querySelector('.empty-state');
    if (emptyState) emptyState.remove();

    notifCount++;
    document.getElementById('notif-count').textContent = notifCount;

    const iconMap = {
        disruption: '🚨',
        success: '✅',
        info: 'ℹ️',
    };

    const timeStr = new Date().toLocaleTimeString('en-IN', {
        hour: '2-digit', minute: '2-digit', second: '2-digit',
    });

    const item = document.createElement('div');
    item.className = `notif-item notif-${type} highlight`;
    item.innerHTML = `
        <div class="notif-icon">${iconMap[type] || 'ℹ️'}</div>
        <div class="notif-content">
            <div class="notif-title">${title}</div>
            <div class="notif-desc">${description}</div>
            <div class="notif-time">${timeStr}</div>
        </div>
    `;

    feed.insertBefore(item, feed.firstChild);
    while (feed.children.length > 50) feed.removeChild(feed.lastChild);
}

// ─── Helpers ─────────────────────────────────────────────
function formatTime(isoString) {
    return new Date(isoString).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}
