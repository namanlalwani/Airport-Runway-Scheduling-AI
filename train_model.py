import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import joblib

def train_priority_model():
    dataset_path = r"C:\Users\ASUS\OneDrive\Desktop\os project2\flight_dataset.xlsx"

    try:
        df = pd.read_excel(dataset_path)
        print("✅ Dataset loaded successfully!")
    except Exception as e:
        print(f"🔄 Creating enhanced dataset: {e}")
        np.random.seed(42)
        n_samples = 1000
        
        data = {
            'plane_type': np.random.choice([
                'Boeing 737', 'Airbus A320', 'Boeing 777', 'Airbus A380', 
                'Regional Jet', 'Cargo Plane', 'Private Jet'
            ], n_samples, p=[0.25, 0.25, 0.15, 0.1, 0.15, 0.05, 0.05]),
            'operation': np.random.choice(['takeoff', 'landing', 'emergency_landing'], n_samples, p=[0.4, 0.5, 0.1]),
            'fuel_level': np.random.uniform(1, 100, n_samples),
            'passengers': np.random.choice([0, 50, 100, 150, 200, 250, 300], n_samples),
            'weather_condition': np.random.choice([
                'clear', 'rain', 'fog', 'storm', 'snow'
            ], n_samples, p=[0.6, 0.2, 0.1, 0.05, 0.05]),
            'priority': np.random.choice([1, 2, 3, 4], n_samples, p=[0.1, 0.2, 0.5, 0.2]),
            'delay': np.random.exponential(20, n_samples),
            'runway_length': np.random.choice([2000, 2500, 3000, 3500], n_samples),
            'cargo_weight': np.random.exponential(10000, n_samples),
            'medical_emergency': np.random.choice([0, 1], n_samples, p=[0.95, 0.05]),
            'vip_onboard': np.random.choice([0, 1], n_samples, p=[0.9, 0.1]),
            'time_of_day': np.random.choice(['morning', 'afternoon', 'evening', 'night'], n_samples)
        }
        
        df = pd.DataFrame(data)
        
        df['urgency_score'] = (
            (100 - df['fuel_level']) * 0.3 +
            (5 - df['priority']) * 18 +
            np.log1p(df['delay']) * 8 +
            (df['passengers'] / 300) * 12 +
            df['medical_emergency'] * 30 +
            df['vip_onboard'] * 15 +
            (df['cargo_weight'] / 50000) * 6 +
            np.random.uniform(1, 10, n_samples)
        )
        
        weather_penalty = {'clear': 0, 'rain': 5, 'fog': 8, 'storm': 15, 'snow': 12}
        df['urgency_score'] += df['weather_condition'].map(weather_penalty)
        
        time_boost = {'morning': 0, 'afternoon': 2, 'evening': 5, 'night': 8}
        df['urgency_score'] += df['time_of_day'].map(time_boost)
        
        df['urgency_score'] = np.clip(df['urgency_score'], 1, 100)
        df.to_excel('flight_dataset.xlsx', index=False)
        print("✅ Enhanced dataset created successfully!")

    enhanced_features = [
        'plane_type', 'operation', 'fuel_level', 'passengers', 
        'weather_condition', 'priority', 'delay', 'runway_length',
        'cargo_weight', 'medical_emergency', 'vip_onboard', 'time_of_day'
    ]
    
    feature_columns = [col for col in enhanced_features if col in df.columns]
    print(f"🎯 Using {len(feature_columns)} features for training")

    if 'urgency_score' not in df.columns:
        df['urgency_score'] = np.random.uniform(1, 100, len(df))

    X = df[feature_columns]
    y = df['urgency_score']

    label_encoders = {}
    categorical_columns = ['plane_type', 'operation', 'weather_condition', 'time_of_day']
    categorical_columns = [col for col in categorical_columns if col in feature_columns]
    
    for col in categorical_columns:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        label_encoders[col] = le
        print(f"🔤 Encoded {col}: {len(le.classes_)} categories")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=pd.cut(y, bins=5)
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    print("🤖 Training Advanced Random Forest...")
    
    rf_model = RandomForestRegressor(
        n_estimators=200,
        max_depth=20,
        min_samples_split=3,
        min_samples_leaf=1,
        max_features='sqrt',
        bootstrap=True,
        random_state=42,
        n_jobs=-1
    )
    
    rf_model.fit(X_train_scaled, y_train)

    y_pred = rf_model.predict(X_test_scaled)
    mse = mean_squared_error(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    cv_scores = cross_val_score(rf_model, X_train_scaled, y_train, cv=5, scoring='r2')
    
    print("\n📊 Advanced Model Performance:")
    print(f"✅ Mean Squared Error: {mse:.4f}")
    print(f"✅ Mean Absolute Error: {mae:.4f}")
    print(f"✅ R² Score: {r2:.4f}")
    print(f"✅ Cross-Validation R²: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

    feature_importance = pd.DataFrame({
        'feature': feature_columns,
        'importance': rf_model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print(f"\n🎯 Top Feature Importances:")
    for _, row in feature_importance.head(6).iterrows():
        print(f"   {row['feature']}: {row['importance']:.3f}")

    joblib.dump(rf_model, 'flight_priority_model.pkl')
    joblib.dump(scaler, 'feature_scaler.pkl')
    joblib.dump(label_encoders, 'label_encoders.pkl')
    joblib.dump(feature_columns, 'feature_columns.pkl')

    print("\n💾 Advanced AI model saved successfully!")
    return rf_model, scaler, label_encoders, feature_columns

if __name__ == "__main__":
    train_priority_model()