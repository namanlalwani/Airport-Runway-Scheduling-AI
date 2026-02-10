from flask import Flask, render_template, jsonify, request
import os
import random
from airport_core import AirportSystem, SchedulingMode

app = Flask(__name__)
airport_system = AirportSystem()

@app.route('/')
def serve_frontend():
    return render_template('index.html')

@app.route('/api/status')
def api_status():
    try:
        status = airport_system.get_system_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/flights/create', methods=['POST'])
def create_flight():
    try:
        flight_data = request.get_json()
        required_fields = {
            'plane_type': 'Boeing 737',
            'operation': 'landing',
            'fuel_level': 50.0,
            'passengers': 0,
            'weather_condition': airport_system.get_current_weather(),
            'priority': 3,
            'delay': 0.0,
            'runway_length': 3000
        }
        for field, default in required_fields.items():
            if field not in flight_data:
                flight_data[field] = default
        flight = airport_system.add_custom_flight(flight_data)
        return jsonify({'message': 'Flight created successfully', 'flight': flight.to_dict()}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/flights/random', methods=['POST'])
def add_random_flight():
    try:
        flight = airport_system.add_random_flight()
        return jsonify({'message': 'Random flight created successfully', 'flight': flight.to_dict()}), 201
    except Exception as e:
        return jsonify({'error': f'Failed to create random flight: {str(e)}'}), 500

@app.route('/api/flights/smart', methods=['POST'])
def add_smart_flight():
    try:
        data = request.get_json() or {}
        scenario = data.get('scenario', 'standard')
        flight = airport_system.add_smart_flight(scenario)
        return jsonify({'message': f'Smart {scenario} flight created', 'flight': flight.to_dict()}), 201
    except Exception as e:
        return jsonify({'error': f'Failed to create smart flight: {str(e)}'}), 500

@app.route('/api/emergency/trigger', methods=['POST'])
def trigger_emergency():
    try:
        data = request.get_json() or {}
        emergency_type = data.get('type', 'medical')
        flight = airport_system.trigger_emergency(emergency_type)
        return jsonify({'message': f'{emergency_type} emergency flight created', 'flight': flight.to_dict()}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/flights/bulk', methods=['POST'])
def add_bulk_flights():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        count = min(data.get('count', 3), 10)
        scenario = data.get('scenario', 'random')
        flights = airport_system.add_bulk_flights(count, scenario)
        return jsonify({'message': f'{count} {scenario} flights created successfully', 'flights': [flight.to_dict() for flight in flights]}), 201
    except Exception as e:
        return jsonify({'error': f'Failed to create bulk flights: {str(e)}'}), 500

@app.route('/api/scheduler/mode', methods=['POST'])
def set_scheduling_mode():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        mode = data.get('mode')
        if mode not in [m.value for m in SchedulingMode]:
            return jsonify({'error': 'Invalid scheduling mode'}), 400
        airport_system.set_scheduling_mode(mode)
        return jsonify({'message': f'Scheduling mode changed to {mode}', 'current_mode': mode})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/system/reset', methods=['POST'])
def reset_system():
    try:
        global airport_system
        airport_system.scheduler_running = False
        airport_system = AirportSystem()
        return jsonify({'message': 'System reset successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/flights/clear-queue', methods=['POST'])
def clear_queue():
    try:
        queued_flights = [f for f in airport_system.flights if f.status == "queued"]
        for flight in queued_flights:
            airport_system.flights.remove(flight)
        return jsonify({'message': f'Cleared {len(queued_flights)} queued flights', 'cleared_count': len(queued_flights)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/flights/priority-boost', methods=['POST'])
def priority_boost():
    try:
        data = request.get_json() or {}
        boost_type = data.get('type', 'all')
        boosted_count = 0
        for flight in airport_system.flights:
            if flight.status == "queued":
                if boost_type == 'all':
                    flight.priority = max(1, flight.priority - 1)
                    boosted_count += 1
                elif boost_type == 'emergency' and flight.priority > 1:
                    flight.priority = 1
                    boosted_count += 1
                elif boost_type == 'high_priority' and flight.priority > 2:
                    flight.priority = 2
                    boosted_count += 1
        return jsonify({'message': f'Priority boost applied to {boosted_count} flights', 'boosted_count': boosted_count, 'boost_type': boost_type})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/system/speed', methods=['POST'])
def set_simulation_speed():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        speed = data.get('speed', 1.0)
        return jsonify({'message': f'Simulation speed set to {speed}x', 'speed': speed})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/weather/change', methods=['POST'])
def change_weather():
    try:
        data = request.get_json() or {}
        weather_type = data.get('weather', 'random')
        if weather_type == 'random':
            new_weather = random.choice(airport_system.weather_conditions)
        else:
            new_weather = weather_type
        old_weather = airport_system.current_weather
        airport_system.current_weather = new_weather
        airport_system.ai_insights_data['weather_impact_count'] += 1
        return jsonify({'message': f'Weather changed from {old_weather} to {new_weather}', 'old_weather': old_weather, 'new_weather': new_weather})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/export', methods=['POST'])
def export_analytics():
    try:
        analytics_data = {
            'total_flights_processed': airport_system.metrics['total_flights_processed'],
            'total_emergencies': airport_system.metrics['emergencies_handled'],
            'ai_decisions_made': airport_system.metrics['ai_decisions_made'],
            'average_wait_time': airport_system.metrics['total_wait_time'] / max(1, airport_system.metrics['total_flights_processed']),
            'system_efficiency': len([f for f in airport_system.flights if f.status == "active"]) / len(airport_system.runways) * 100,
            'ai_insights': airport_system.get_ai_insights()
        }
        return jsonify({'message': 'Analytics data exported successfully', 'analytics': analytics_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        response = jsonify({'status': 'success'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

if __name__ == '__main__':
    try:
        with open('flight_priority_model.pkl', 'rb'):
            print("✅ Advanced AI Model Ready!")
    except FileNotFoundError:
        print("🤖 Training Advanced AI Model...")
        from train_model import train_priority_model
        train_priority_model()
    print("🚀 AI Airport System Running: http://localhost:5000")
    print("🌤️  Weather simulation active - weather will change randomly")
    print("🎮 Enhanced controls available: Priority Boost, Clear Queue, Weather Control")
    app.run(debug=True, host='0.0.0.0', port=5000)
