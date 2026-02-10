let currentData = null;
let currentMode = 'AI';

document.addEventListener('DOMContentLoaded', function() {
    initializeSystem();
});

function initializeSystem() {
    updateTime();
    updateModeButtons(currentMode);
    fetchSystemStatus();
    
    setInterval(updateTime, 1000);
    setInterval(fetchSystemStatus, 2000);
}

function updateTime() {
    const now = new Date();
    document.getElementById('current-time').textContent = now.toLocaleString();
}

function updateModeButtons(mode) {
    const modes = ['AI', 'PRIORITY', 'FCFS', 'HYBRID_AI'];
    const buttons = document.querySelectorAll('.mode-btn');
    
    buttons.forEach(btn => {
        btn.classList.remove('active');
    });
    
    const index = modes.indexOf(mode);
    if (index !== -1) {
        buttons[index].classList.add('active');
    }
}

async function fetchSystemStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        
        if (!data.error) {
            currentData = data;
            updateDashboard(data);
        }
    } catch (error) {
        console.error('Error fetching system status:', error);
    }
}

function updateDashboard(data) {
    updateModeDisplay(data.scheduling_mode);
    updateCounts(data);
    updateMetrics(data.metrics);
    updateRunways(data.runway_usage, data.active_flights);
    updateFlights('active-flights', data.active_flights, 'active');
    updateFlights('queued-flights', data.queued_flights, 'queued');
    updateAIInsights(data.ai_insights);
    updateWeather(data.current_weather, data.ai_insights?.weather_impact);
}

function updateModeDisplay(mode) {
    currentMode = mode;
    document.getElementById('mode-text').textContent = mode;
    updateModeButtons(mode);
}

function updateCounts(data) {
    document.getElementById('active-count').textContent = data.active_flights.length + ' Active';
    document.getElementById('queued-count').textContent = data.queued_flights.length + ' Queued';
}

function updateMetrics(metrics) {
    document.getElementById('metric-processed').textContent = metrics.total_flights_processed;
    document.getElementById('metric-wait').textContent = metrics.average_wait_time + ' min';
    document.getElementById('metric-emergencies').textContent = metrics.emergencies_handled;
    document.getElementById('metric-ai').textContent = metrics.ai_decisions_made;
}

function updateRunways(runwayUsage, activeFlights) {
    const container = document.getElementById('runways-container');
    container.innerHTML = '';

    for (const [runway, flightId] of Object.entries(runwayUsage)) {
        const flight = activeFlights.find(f => f.flight_id === flightId);
        const isOccupied = flightId !== null;

        const runwayCard = document.createElement('div');
        runwayCard.className = `runway ${isOccupied ? 'busy' : 'free'} fade-in`;
        
        if (isOccupied) {
            runwayCard.innerHTML = `
                <div style="font-size: 1.1rem; font-weight: bold; margin-bottom: 0.5rem;">Runway ${runway}</div>
                <div style="display: flex; flex-direction: column; gap: 0.3rem; font-size: 0.8rem;">
                    <div style="font-weight: bold; color: #dc2626;">${flight.flight_id}</div>
                    <div style="color: #6b7280;">${flight.plane_type}</div>
                    <div style="color: #6b7280; text-transform: capitalize;">${flight.operation}</div>
                    <div style="font-weight: 600; ${flight.fuel_level < 20 ? 'color: #dc2626' : 'color: #059669'}">
                        ${flight.fuel_level}% Fuel
                    </div>
                </div>
            `;
        } else {
            runwayCard.innerHTML = `
                <div style="color: #059669; font-weight: 600;">
                    <i class="fas fa-check-circle" style="font-size: 2rem; margin-bottom: 0.5rem;"></i>
                    <div>Available</div>
                </div>
            `;
        }
        
        container.appendChild(runwayCard);
    }
}

function updateFlights(containerId, flights, type) {
    const container = document.getElementById(containerId);
    
    if (flights.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-plane-slash" style="font-size: 3rem; margin-bottom: 1rem;"></i>
                <p>No ${type} flights</p>
                <p style="font-size: 0.8rem; margin-top: 0.5rem;">Add flights using the quick actions</p>
            </div>
        `;
        return;
    }

    container.innerHTML = flights.map(flight => {
        const urgencyClass = getUrgencyClass(flight.urgency_score);
        const statusClass = type === 'active' ? 'status-active' : 'status-queued';
        const statusText = type === 'active' ? 'ACTIVE' : 'QUEUED';

        return `
            <div class="flight-card ${urgencyClass} fade-in">
                <div class="flight-header">
                    <div>
                        <div class="flight-id">${flight.flight_id}</div>
                        <div class="flight-details">${flight.plane_type} • ${flight.operation}</div>
                    </div>
                    <div style="text-align: right;">
                        <div class="flight-status ${statusClass}">${statusText}</div>
                        ${type === 'queued' ? `
                            <div style="margin-top: 0.3rem; font-size: 1.1rem; font-weight: bold; ${getUrgencyColor(flight.urgency_score)}">
                                ${flight.urgency_score}
                            </div>
                            <div style="font-size: 0.7rem; color: #6b7280;">AI Confidence: ${(flight.confidence_score * 100).toFixed(0)}%</div>
                        ` : ''}
                    </div>
                </div>
                
                <div class="flight-metrics">
                    <div class="metric-item">
                        <i class="fas fa-gas-pump" style="${flight.fuel_level < 20 ? 'color: #dc2626' : 'color: #6b7280'}"></i>
                        <span>${flight.fuel_level}% Fuel</span>
                    </div>
                    <div class="metric-item">
                        <i class="fas fa-users" style="color: #6b7280"></i>
                        <span>${flight.passengers} Passengers</span>
                    </div>
                    <div class="metric-item">
                        <i class="fas fa-star" style="color: #6b7280"></i>
                        <span>Priority ${flight.priority}</span>
                    </div>
                    <div class="metric-item">
                        <i class="fas fa-clock" style="color: #6b7280"></i>
                        <span>${flight.delay.toFixed(0)}m Delay</span>
                    </div>
                </div>

                ${flight.medical_emergency ? `
                    <div class="emergency-badge">
                        <i class="fas fa-plus-circle" style="margin-right: 0.3rem;"></i> Medical Emergency
                    </div>
                ` : ''}

                ${flight.vip_onboard ? `
                    <div class="vip-badge">
                        <i class="fas fa-crown" style="margin-right: 0.3rem;"></i> VIP Onboard
                    </div>
                ` : ''}

                ${flight.ai_explanation && type === 'queued' ? `
                    <div class="ai-analysis">
                        <div style="font-weight: 600; margin-bottom: 0.3rem; display: flex; align-items: center;">
                            <i class="fas fa-robot" style="margin-right: 0.3rem;"></i> AI Analysis:
                        </div>
                        <div style="margin-bottom: 0.5rem;">${flight.ai_explanation}</div>
                        <div class="ai-recommendation">${flight.recommended_action}</div>
                        ${flight.ai_decision_factors && flight.ai_decision_factors.length > 0 ? `
                            <div style="margin-top: 0.5rem;">
                                <div style="font-weight: 600; font-size: 0.7rem; margin-bottom: 0.3rem;">Decision Factors:</div>
                                ${flight.ai_decision_factors.map(factor => 
                                    `<div style="font-size: 0.7rem;">• ${factor}</div>`
                                ).join('')}
                            </div>
                        ` : ''}
                    </div>
                ` : ''}

                ${flight.assigned_runway ? `
                    <div style="margin-top: 0.8rem; padding-top: 0.5rem; border-top: 1px solid #e5e7eb; font-size: 0.8rem; font-weight: 600; color: #3b82f6;">
                        Assigned to Runway ${flight.assigned_runway}
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

function updateAIInsights(insights) {
    const container = document.getElementById('ai-insights');
    
    if (!insights || insights.total_predictions === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-robot" style="font-size: 3rem; margin-bottom: 1rem;"></i>
                <p>Add flights to see AI insights</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="insight-item">
            <span class="insight-label">Total Predictions</span>
            <span class="insight-value value-neutral">${insights.total_predictions}</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">High Urgency Flights</span>
            <span class="insight-value value-high">${insights.high_urgency_flights}</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">Avg Processing Time</span>
            <span class="insight-value value-medium">${insights.avg_processing_time}s</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">Weather Impact Events</span>
            <span class="insight-value value-neutral">${insights.weather_impact_count}</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">AI Confidence</span>
            <span class="insight-value ${getConfidenceColor(insights.ai_confidence_avg)}">${insights.ai_confidence_avg}%</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">System Efficiency</span>
            <span class="insight-value ${getEfficiencyColor(insights.system_efficiency)}">${insights.system_efficiency}%</span>
        </div>
        <div class="insight-item">
            <span class="insight-label">Decision Accuracy</span>
            <span class="insight-value ${getAccuracyColor(insights.decision_accuracy)}">${insights.decision_accuracy}%</span>
        </div>
    `;
}

function updateWeather(condition, impact) {
    const conditionElement = document.getElementById('weather-condition');
    const impactElement = document.getElementById('weather-impact');
    const iconElement = document.querySelector('.weather-icon i');
    
    conditionElement.textContent = condition.charAt(0).toUpperCase() + condition.slice(1);
    impactElement.textContent = `Impact: ${impact || 'Unknown'}`;
    
    const weatherIcons = {
        'clear': 'fa-sun',
        'rain': 'fa-cloud-rain',
        'fog': 'fa-smog',
        'storm': 'fa-bolt',
        'snow': 'fa-snowflake'
    };
    
    const iconClass = weatherIcons[condition] || 'fa-sun';
    const weatherColors = {
        'clear': 'text-yellow-500',
        'rain': 'text-blue-500',
        'fog': 'text-gray-500',
        'storm': 'text-purple-500',
        'snow': 'text-blue-300'
    };
    const colorClass = weatherColors[condition] || 'text-yellow-500';
    
    iconElement.className = `fas ${iconClass} text-4xl ${colorClass}`;
}

function getUrgencyClass(score) {
    if (score >= 80) return 'urgency-critical';
    if (score >= 65) return 'urgency-high';
    if (score >= 45) return 'urgency-medium';
    return 'urgency-low';
}

function getUrgencyColor(score) {
    if (score >= 80) return 'color: #dc2626';
    if (score >= 65) return 'color: #ea580c';
    return 'color: #059669';
}

function getConfidenceColor(confidence) {
    if (confidence >= 80) return 'value-low';
    if (confidence >= 60) return 'value-medium';
    return 'value-high';
}

function getEfficiencyColor(efficiency) {
    if (efficiency >= 80) return 'value-low';
    if (efficiency >= 60) return 'value-medium';
    return 'value-high';
}

function getAccuracyColor(accuracy) {
    if (accuracy >= 85) return 'value-low';
    if (accuracy >= 70) return 'value-medium';
    return 'value-high';
}

async function addRandomFlight() {
    try {
        const response = await fetch('/api/flights/random', { 
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to add random flight');
        }
        
        showNotification('✅ Random flight added successfully', 'success');
    } catch (error) {
        console.error('Error adding random flight:', error);
        showNotification(`❌ ${error.message}`, 'error');
    }
}

async function addSmartFlight(scenario) {
    try {
        const response = await fetch('/api/flights/smart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ scenario })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `Failed to add ${scenario} flight`);
        }
        
        showNotification(`✅ ${scenario} flight added successfully`, 'success');
    } catch (error) {
        console.error(`Error adding ${scenario} flight:`, error);
        showNotification(`❌ ${error.message}`, 'error');
    }
}

async function setSchedulingMode(mode) {
    try {
        const response = await fetch('/api/scheduler/mode', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to change scheduling mode');
        }
        
        showNotification(`🔄 Scheduling mode changed to ${mode}`, 'success');
    } catch (error) {
        console.error('Error changing scheduling mode:', error);
        showNotification(`❌ ${error.message}`, 'error');
    }
}

function showBulkModal() {
    document.getElementById('bulk-modal').classList.add('show');
}

function hideBulkModal() {
    document.getElementById('bulk-modal').classList.remove('show');
}

async function addBulkFlights() {
    const count = parseInt(document.getElementById('bulk-count').value);
    const scenario = document.getElementById('bulk-scenario').value;
    
    try {
        const response = await fetch('/api/flights/bulk', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ count, scenario })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to add bulk flights');
        }
        
        showNotification(`✅ ${count} ${scenario} flights added successfully!`, 'success');
        hideBulkModal();
    } catch (error) {
        console.error('Error adding bulk flights:', error);
        showNotification(`❌ ${error.message}`, 'error');
    }
}

function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification ${type} fade-in`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => notification.classList.add('show'), 100);
    
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            if (document.body.contains(notification)) {
                document.body.removeChild(notification);
            }
        }, 300);
    }, 4000);
}

document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
        hideBulkModal();
    }
});

document.getElementById('bulk-modal').addEventListener('click', function(event) {
    if (event.target === this) {
        hideBulkModal();
    }
});