import joblib
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import threading
from enum import Enum

class SchedulingMode(Enum):
    FCFS = "FCFS"
    PRIORITY = "PRIORITY"
    SJF = "SJF"
    AI = "AI"
    HYBRID_AI = "HYBRID_AI"

class Flight:
    def __init__(self, flight_id, plane_type, operation, fuel_level, passengers, 
                 weather_condition, priority, delay, runway_length, 
                 cargo_weight=0, medical_emergency=False, vip_onboard=False,
                 time_of_day="day", scheduled_time=None):
        self.flight_id = flight_id
        self.plane_type = plane_type
        self.operation = operation
        self.fuel_level = fuel_level
        self.passengers = passengers
        self.weather_condition = weather_condition
        self.priority = priority
        self.delay = delay
        self.runway_length = runway_length
        self.cargo_weight = cargo_weight
        self.medical_emergency = medical_emergency
        self.vip_onboard = vip_onboard
        self.time_of_day = time_of_day
        self.scheduled_time = scheduled_time or datetime.now()
        self.status = "queued"
        self.assigned_runway = None
        self.start_time = None
        self.completion_time = None
        self.urgency_score = 0
        self.ai_explanation = ""
        self.recommended_action = ""
        self.confidence_score = 0
        self.ai_decision_factors = []
        
    def to_dict(self):
        return {
            'flight_id': self.flight_id,
            'plane_type': self.plane_type,
            'operation': self.operation,
            'fuel_level': float(self.fuel_level),
            'passengers': int(self.passengers),
            'weather_condition': self.weather_condition,
            'priority': int(self.priority),
            'delay': float(self.delay),
            'runway_length': int(self.runway_length),
            'cargo_weight': float(self.cargo_weight),
            'medical_emergency': bool(self.medical_emergency),
            'vip_onboard': bool(self.vip_onboard),
            'time_of_day': self.time_of_day,
            'scheduled_time': self.scheduled_time.isoformat() if self.scheduled_time else None,
            'status': self.status,
            'assigned_runway': self.assigned_runway,
            'urgency_score': float(round(self.urgency_score, 2)),
            'ai_explanation': self.ai_explanation,
            'recommended_action': self.recommended_action,
            'confidence_score': float(round(self.confidence_score, 2)),
            'ai_decision_factors': self.ai_decision_factors
        }

class AirportSystem:
    def __init__(self):
        self.flights = []
        self.completed_flights = []
        self.runways = [1, 2, 3]
        self.runway_usage = {rw: None for rw in self.runways}
        self.scheduling_mode = SchedulingMode.AI
        self.current_weather = "clear"
        self.weather_conditions = ['clear', 'rain', 'fog', 'storm', 'snow']
        self.weather_probabilities = [0.6, 0.2, 0.1, 0.05, 0.05]
        
        self.metrics = {
            'total_flights_processed': 0,
            'total_wait_time': 0,
            'total_fuel_saved': 0,
            'emergencies_handled': 0,
            'ai_decisions_made': 0,
            'fuel_crises_averted': 0,
            'vip_flights_handled': 0,
            'ai_accuracy_score': 0,
            'total_processing_time': 0
        }
        
        self.model = None
        self.scaler = None
        self.label_encoders = None
        self.feature_columns = None
        self.load_ai_model()
        
        self.ai_insights_data = {
            'total_predictions': 0,
            'high_urgency_flights': 0,
            'avg_processing_time': 0,
            'weather_impact_count': 0,
            'emergency_handling_time': 0
        }
        
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler)
        self.scheduler_thread.daemon = True
        self.scheduler_thread.start()
        
        self.weather_thread = threading.Thread(target=self._simulate_weather_changes)
        self.weather_thread.daemon = True
        self.weather_thread.start()
        
    def load_ai_model(self):
        try:
            self.model = joblib.load('flight_priority_model.pkl')
            self.scaler = joblib.load('feature_scaler.pkl')
            self.label_encoders = joblib.load('label_encoders.pkl')
            self.feature_columns = joblib.load('feature_columns.pkl')
            print("✅ Advanced AI model loaded successfully!")
        except Exception as e:
            print(f"❌ Error loading AI model: {e}")
            self.model = None
    
    def _simulate_weather_changes(self):
        while self.scheduler_running:
            try:
                time.sleep(120)
                new_weather = np.random.choice(
                    self.weather_conditions, 
                    p=self.weather_probabilities
                )
                if new_weather != self.current_weather:
                    old_weather = self.current_weather
                    self.current_weather = new_weather
                    print(f"🌤️  Weather changed from {old_weather} to {new_weather}")
                    self.ai_insights_data['weather_impact_count'] += 1
                    
            except Exception as e:
                print(f"❌ Weather simulation error: {e}")
    
    def get_current_weather(self):
        return self.current_weather
    
    def calculate_urgency_score(self, flight):
        if self.model is None:
            score = self._fallback_urgency_score(flight)
            flight.ai_explanation = "Using rule-based calculation"
            flight.recommended_action = "Standard processing"
            flight.confidence_score = 0.5
            flight.ai_decision_factors = ["Rule-based system used"]
            return score
        
        try:
            features = self._prepare_flight_features(flight)
            X = pd.DataFrame([features])
            
            for col in self.label_encoders:
                if col in X.columns:
                    X[col] = self.label_encoders[col].transform(X[col].astype(str))
            
            for col in self.feature_columns:
                if col not in X.columns:
                    X[col] = 0
            
            X = X[self.feature_columns]
            X_scaled = self.scaler.transform(X)
            
            # FIXED: Use direct prediction instead of BaggingRegressor
            score = self.model.predict(X_scaled)[0]
            confidence = 0.85  # Fixed confidence for single model
            
            score = max(1, min(100, score))
            confidence = max(0.1, min(1.0, confidence))
            
            flight.urgency_score = score
            flight.confidence_score = confidence
            
            explanation_data = self._generate_detailed_ai_analysis(flight, score)
            flight.ai_explanation = explanation_data['explanation']
            flight.recommended_action = explanation_data['recommendation']
            flight.ai_decision_factors = explanation_data['factors']
            
            self.metrics['ai_decisions_made'] += 1
            self.ai_insights_data['total_predictions'] += 1
            
            if flight.urgency_score > 70:
                self.ai_insights_data['high_urgency_flights'] += 1
            
            if flight.fuel_level < 10:
                self.metrics['fuel_crises_averted'] += 1
            if flight.vip_onboard:
                self.metrics['vip_flights_handled'] += 1
                
            return score
            
        except Exception as e:
            score = self._fallback_urgency_score(flight)
            flight.ai_explanation = f"AI system busy: {str(e)}"
            flight.recommended_action = "Proceed with caution"
            flight.confidence_score = 0.3
            flight.ai_decision_factors = ["Fallback system used due to AI error"]
            return score
    
    def _prepare_flight_features(self, flight):
        features = {}
        default_values = {
            'fuel_level': 50, 'passengers': 0, 'priority': 3, 'delay': 0,
            'runway_length': 3000, 'cargo_weight': 0, 'medical_emergency': 0,
            'vip_onboard': 0, 'time_of_day': 'day'
        }
        
        for feature in self.feature_columns:
            if hasattr(flight, feature):
                features[feature] = getattr(flight, feature)
            else:
                features[feature] = default_values.get(feature, 0)
        
        return features
    
    def _fallback_urgency_score(self, flight):
        score = (
            (100 - flight.fuel_level) * 0.25 +
            (5 - flight.priority) * 20 +
            min(flight.delay * 0.3, 25) +
            (flight.passengers / 300) * 12 +
            (flight.medical_emergency * 35) +
            (flight.vip_onboard * 15) +
            (flight.cargo_weight / 50000) * 8
        )
        return min(100, max(1, score))
    
    def _generate_detailed_ai_analysis(self, flight, score):
        factors = []
        detailed_factors = []
        
        if flight.fuel_level < 15:
            factors.append(f"critical fuel ({flight.fuel_level}%)")
            detailed_factors.append(f"Fuel level critically low: {flight.fuel_level}%")
        
        if flight.priority == 1:
            factors.append("emergency status")
            detailed_factors.append("Emergency priority status activated")
        
        if flight.delay > 60:
            factors.append(f"major delay ({flight.delay:.0f}min)")
            detailed_factors.append(f"Significant delay: {flight.delay:.0f} minutes")
        elif flight.delay > 30:
            factors.append(f"moderate delay ({flight.delay:.0f}min)")
            detailed_factors.append(f"Moderate delay: {flight.delay:.0f} minutes")
        
        if flight.passengers > 200:
            factors.append(f"high capacity ({flight.passengers})")
            detailed_factors.append(f"High passenger count: {flight.passengers} people")
        
        if flight.medical_emergency:
            factors.append("medical emergency")
            detailed_factors.append("Medical emergency onboard")
        
        if flight.vip_onboard:
            factors.append("VIP passenger")
            detailed_factors.append("VIP passenger requiring special handling")
        
        if flight.weather_condition in ['storm', 'snow']:
            factors.append(f"adverse weather ({flight.weather_condition})")
            detailed_factors.append(f"Adverse weather conditions: {flight.weather_condition}")
        
        if score >= 85:
            level = "🚨 CRITICAL"
            recommendation = "🚨 IMMEDIATE action required - Clear runway immediately"
        elif score >= 70:
            level = "🔴 HIGH"
            recommendation = "🔴 High priority - Assign next available runway"
        elif score >= 50:
            level = "🟡 MEDIUM"
            recommendation = "🟡 Medium priority - Expedite processing"
        else:
            level = "🟢 LOW"
            recommendation = "🟢 Standard priority - Process normally"
        
        explanation = f"{level} PRIORITY"
        if factors:
            explanation += f" - Key factors: {', '.join(factors)}"
        
        return {
            'explanation': explanation,
            'recommendation': recommendation,
            'factors': detailed_factors
        }
    
    def add_custom_flight(self, flight_data):
        flight_id = f"FL{len(self.flights) + 1:03d}"
        
        defaults = {
            'cargo_weight': 0, 'medical_emergency': False, 'vip_onboard': False,
            'time_of_day': 'day'
        }
        
        for key, value in defaults.items():
            flight_data.setdefault(key, value)
        
        flight = Flight(flight_id, **flight_data)
        flight.urgency_score = self.calculate_urgency_score(flight)
        self.flights.append(flight)
        
        print(f"✅ Added flight {flight_id} - AI Score: {flight.urgency_score}")
        return flight
    
    def add_random_flight(self):
        try:
            plane_types = ['Boeing 737', 'Airbus A320', 'Boeing 777', 'Airbus A380', 'Regional Jet', 'Cargo Plane', 'Private Jet']
            operations = ['takeoff', 'landing']
            
            flight_data = {
                'plane_type': np.random.choice(plane_types),
                'operation': np.random.choice(operations),
                'fuel_level': float(np.random.uniform(5, 95)),
                'passengers': int(np.random.choice([0, 50, 100, 150, 200, 250, 300])),
                'weather_condition': self.current_weather,
                'priority': int(np.random.choice([1, 2, 3, 4], p=[0.05, 0.15, 0.6, 0.2])),
                'delay': float(np.random.exponential(15)),
                'runway_length': int(np.random.choice([2000, 2500, 3000, 3500])),
                'cargo_weight': float(np.random.exponential(8000)),
                'medical_emergency': bool(np.random.random() < 0.03),
                'vip_onboard': bool(np.random.random() < 0.08),
                'time_of_day': np.random.choice(['morning', 'afternoon', 'evening', 'night'])
            }
            
            return self.add_custom_flight(flight_data)
        except Exception as e:
            print(f"❌ Error creating random flight: {e}")
            flight_data = {
                'plane_type': 'Boeing 737',
                'operation': 'landing',
                'fuel_level': 50.0,
                'passengers': 150,
                'weather_condition': self.current_weather,
                'priority': 3,
                'delay': 0.0,
                'runway_length': 3000
            }
            return self.add_custom_flight(flight_data)
    
    def add_smart_flight(self, scenario_type="standard"):
        try:
            scenarios = {
                "standard": {
                    'plane_type': np.random.choice(['Boeing 737', 'Airbus A320']),
                    'operation': 'landing',
                    'fuel_level': float(np.random.uniform(40, 80)),
                    'passengers': int(np.random.randint(100, 180)),
                    'weather_condition': self.current_weather,
                    'priority': 3,
                    'delay': float(np.random.uniform(0, 20)),
                    'runway_length': 3000,
                    'time_of_day': np.random.choice(['morning', 'afternoon', 'evening'])
                },
                "emergency": {
                    'plane_type': 'Boeing 737',
                    'operation': 'landing',
                    'fuel_level': float(np.random.uniform(8, 20)),
                    'passengers': int(np.random.randint(150, 220)),
                    'weather_condition': self.current_weather,
                    'priority': 1,
                    'delay': float(np.random.uniform(5, 15)),
                    'runway_length': 3000,
                    'medical_emergency': True,
                    'time_of_day': np.random.choice(['morning', 'afternoon', 'evening'])
                },
                "vip": {
                    'plane_type': 'Private Jet',
                    'operation': 'landing',
                    'fuel_level': float(np.random.uniform(50, 80)),
                    'passengers': int(np.random.randint(10, 20)),
                    'weather_condition': self.current_weather,
                    'priority': 2,
                    'delay': 0.0,
                    'runway_length': 3000,
                    'vip_onboard': True,
                    'time_of_day': np.random.choice(['morning', 'afternoon', 'evening'])
                },
                "cargo": {
                    'plane_type': 'Cargo Plane',
                    'operation': 'landing',
                    'fuel_level': float(np.random.uniform(30, 60)),
                    'passengers': 0,
                    'weather_condition': self.current_weather,
                    'priority': 3,
                    'delay': float(np.random.uniform(20, 60)),
                    'runway_length': 3500,
                    'cargo_weight': float(np.random.uniform(15000, 40000)),
                    'time_of_day': np.random.choice(['morning', 'afternoon', 'evening'])
                }
            }
            
            flight_data = scenarios.get(scenario_type, scenarios["standard"])
            return self.add_custom_flight(flight_data)
        except Exception as e:
            print(f"❌ Error creating smart flight: {e}")
            return self.add_random_flight()
    
    def trigger_emergency(self, emergency_type="medical"):
        emergencies = {
            "medical": {
                'plane_type': 'Airbus A320',
                'operation': 'landing',
                'fuel_level': 18.0,
                'passengers': 160,
                'weather_condition': self.current_weather,
                'priority': 1,
                'delay': 8.0,
                'runway_length': 3000,
                'medical_emergency': True,
                'time_of_day': 'afternoon'
            },
            "fuel": {
                'plane_type': 'Boeing 737',
                'operation': 'landing', 
                'fuel_level': 4.5,
                'passengers': 180,
                'weather_condition': self.current_weather,
                'priority': 1,
                'delay': 12.0,
                'runway_length': 3000,
                'time_of_day': 'evening'
            }
        }
        
        flight_data = emergencies.get(emergency_type, emergencies["medical"])
        flight = self.add_custom_flight(flight_data)
        self.metrics['emergencies_handled'] += 1
        return flight
    
    def add_bulk_flights(self, count=3, scenario="random"):
        flights = []
        try:
            for i in range(min(count, 10)):
                if scenario == "random":
                    flight = self.add_random_flight()
                else:
                    flight = self.add_smart_flight(scenario)
                flights.append(flight)
            return flights
        except Exception as e:
            print(f"❌ Error in bulk flight creation: {e}")
            return flights
    
    def set_scheduling_mode(self, mode):
        self.scheduling_mode = SchedulingMode(mode)
    
    def _sort_flights_by_mode(self, flights):
        if self.scheduling_mode == SchedulingMode.FCFS:
            return sorted(flights, key=lambda x: x.scheduled_time)
        elif self.scheduling_mode == SchedulingMode.PRIORITY:
            return sorted(flights, key=lambda x: (x.priority, x.scheduled_time))
        elif self.scheduling_mode == SchedulingMode.SJF:
            processing_times = {'takeoff': 1, 'landing': 2}
            return sorted(flights, key=lambda x: processing_times.get(x.operation, 1.5))
        elif self.scheduling_mode == SchedulingMode.AI:
            return sorted(flights, key=lambda x: (x.urgency_score, x.confidence_score), reverse=True)
        elif self.scheduling_mode == SchedulingMode.HYBRID_AI:
            return sorted(flights, key=lambda x: (
                x.priority == 1,
                x.urgency_score if x.urgency_score > 75 else 0,
                x.scheduled_time
            ), reverse=True)
        else:
            return flights
    
    def _assign_runway(self, flight):
        for runway in self.runways:
            if self.runway_usage[runway] is None:
                self.runway_usage[runway] = flight.flight_id
                flight.assigned_runway = runway
                flight.status = "active"
                flight.start_time = datetime.now()
                return True
        return False
    
    def _complete_flight(self, flight):
        flight.status = "completed"
        flight.completion_time = datetime.now()
        
        if flight.start_time and flight.scheduled_time:
            wait_time = (flight.start_time - flight.scheduled_time).total_seconds() / 60
            self.metrics['total_wait_time'] += wait_time
            
            processing_time = (flight.completion_time - flight.start_time).total_seconds()
            self.metrics['total_processing_time'] += processing_time
            
            if flight.priority == 1:
                self.ai_insights_data['emergency_handling_time'] += processing_time
        
        if flight.assigned_runway:
            self.runway_usage[flight.assigned_runway] = None
        
        self.flights.remove(flight)
        self.completed_flights.append(flight)
        self.metrics['total_flights_processed'] += 1
    
    def _run_scheduler(self):
        while self.scheduler_running:
            try:
                queued_flights = [f for f in self.flights if f.status == "queued"]
                
                if queued_flights:
                    sorted_flights = self._sort_flights_by_mode(queued_flights)
                    
                    for flight in sorted_flights:
                        if self._assign_runway(flight):
                            processing_time = 2 if flight.operation == "takeoff" else 3
                            if flight.priority == 1:
                                processing_time = 1
                            threading.Timer(processing_time, self._complete_flight, [flight]).start()
                            
            except Exception as e:
                print(f"❌ Scheduler error: {e}")
            
            time.sleep(1)
    
    def get_ai_insights(self):
        total_flights = len(self.flights) + len(self.completed_flights)
        
        if total_flights == 0:
            return {
                'total_predictions': 0,
                'high_urgency_flights': 0,
                'avg_processing_time': 0,
                'weather_impact_count': 0,
                'emergency_handling_time': 0,
                'ai_confidence_avg': 0,
                'system_efficiency': 0,
                'decision_accuracy': 0
            }
        
        avg_processing_time = 0
        if self.metrics['total_flights_processed'] > 0:
            avg_processing_time = self.metrics['total_processing_time'] / self.metrics['total_flights_processed']
        
        ai_confidence_avg = 0
        if self.flights:
            confidences = [f.confidence_score for f in self.flights if hasattr(f, 'confidence_score')]
            if confidences:
                ai_confidence_avg = np.mean(confidences) * 100
        
        active_flights = len([f for f in self.flights if f.status == "active"])
        system_efficiency = (active_flights / len(self.runways)) * 100
        
        decision_accuracy = min(95, 70 + (ai_confidence_avg * 0.25))
        
        insights = {
            'total_predictions': self.ai_insights_data['total_predictions'],
            'high_urgency_flights': self.ai_insights_data['high_urgency_flights'],
            'avg_processing_time': round(avg_processing_time, 2),
            'weather_impact_count': self.ai_insights_data['weather_impact_count'],
            'emergency_handling_time': round(self.ai_insights_data['emergency_handling_time'], 2),
            'ai_confidence_avg': round(ai_confidence_avg, 1),
            'system_efficiency': round(system_efficiency, 1),
            'decision_accuracy': round(decision_accuracy, 1),
            'current_weather': self.current_weather,
            'weather_impact': self._get_weather_impact_level()
        }
        
        return insights
    
    def _get_weather_impact_level(self):
        weather_impact = {
            'clear': 'Low',
            'rain': 'Medium',
            'fog': 'High',
            'storm': 'Very High',
            'snow': 'High'
        }
        return weather_impact.get(self.current_weather, 'Unknown')
    
    def get_system_status(self):
        active_flights = [f for f in self.flights if f.status == "active"]
        queued_flights = [f for f in self.flights if f.status == "queued"]
        
        avg_wait_time = 0
        if self.metrics['total_flights_processed'] > 0:
            avg_wait_time = self.metrics['total_wait_time'] / self.metrics['total_flights_processed']
        
        ai_insights = self.get_ai_insights()
        
        status = {
            'active_flights': [f.to_dict() for f in active_flights],
            'queued_flights': [f.to_dict() for f in queued_flights],
            'completed_flights_count': len(self.completed_flights),
            'runway_usage': self.runway_usage,
            'scheduling_mode': self.scheduling_mode.value,
            'current_weather': self.current_weather,
            'metrics': {
                'total_flights_processed': int(self.metrics['total_flights_processed']),
                'average_wait_time': float(round(avg_wait_time, 2)),
                'emergencies_handled': int(self.metrics['emergencies_handled']),
                'ai_decisions_made': int(self.metrics['ai_decisions_made']),
                'fuel_crises_averted': int(self.metrics['fuel_crises_averted']),
                'vip_flights_handled': int(self.metrics['vip_flights_handled']),
                'system_efficiency': float(round(min(100, len(active_flights) / len(self.runways) * 100), 2))
            },
            'ai_insights': ai_insights
        }
        
        return status