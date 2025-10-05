# -*- coding: utf-8 -*-
"""
Train a planet classifier using NASA Kepler exoplanet data.
Uses koi_disposition as target (1=confirmed planet, 0=false positive/candidate)
"""

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
import joblib
import json

# ---------- CONFIG ----------
DATA_FILE = "NasaData.xlsx"
MODEL_OUT = "models/kepler_planet_model.pkl"
LABELS_JSON = "models/kepler_labels.json"
TEST_SIZE = 0.2
RANDOM_STATE = 42
# ----------------------------

def load_kepler_data():
    """Load and process Kepler dataset"""
    df = pd.read_excel(DATA_FILE)
    print(f"Loaded {len(df)} Kepler objects")
    print(f"Confirmed planets: {sum(df['koi_disposition'] == 1)}")
    print(f"False positives/candidates: {sum(df['koi_disposition'] == 0)}")
    return df

def create_features(df):
    """Create features from Kepler data"""
    features_df = df.copy()
    # Direct mappings
    features_df['radius_earth_radii'] = df['koi_prad']
    features_df['orbital_period_days'] = df['koi_period']
    features_df['surface_temp_kelvin'] = df['koi_teq']

    # Estimate mass from radius (mass-radius relationship)
    def estimate_mass(radius):
        if pd.isna(radius):
            return np.nan
        elif radius < 1.5:
            return radius ** 2.06
        else:
            return radius ** 0.71
    features_df['mass_earth_masses'] = features_df['radius_earth_radii'].apply(estimate_mass)

    # Estimate distance from star using Kepler's 3rd law (assuming solar mass star)
    period_years = features_df['orbital_period_days'] / 365.25
    features_df['distance_from_star_au'] = (period_years ** 2 * 1.0) ** (1/3)

    # Infer composition from radius
    def infer_composition(radius):
        if pd.isna(radius):
            return 'unknown'
        elif radius < 1.5:
            return 'rocky'
        elif radius < 4.0:
            return 'gaseous'
        else:
            return 'gaseous'
    features_df['composition'] = features_df['radius_earth_radii'].apply(infer_composition)

    # Infer atmosphere from size and temperature
    def has_atmosphere(radius, temp):
        if pd.isna(radius) or pd.isna(temp):
            return False
        return radius > 0.8 and 200 < temp < 1000
    features_df['has_atmosphere'] = [
        has_atmosphere(r, t) for r, t in 
        zip(features_df['radius_earth_radii'], features_df['surface_temp_kelvin'])
    ]

    # Cleared orbit: True for confirmed planets, False for candidates
    features_df['cleared_orbit'] = features_df['koi_disposition'] == 1

    # Target variable
    features_df['is_planet'] = features_df['koi_disposition'] == 1

    return features_df

def preprocess_data(df):
    """Prepare features and target"""
    df_clean = df.dropna(subset=['radius_earth_radii', 'orbital_period_days', 'surface_temp_kelvin'])
    numerical_features = [
        'mass_earth_masses',
        'radius_earth_radii',
        'orbital_period_days',
        'distance_from_star_au',
        'surface_temp_kelvin'
    ]
    categorical_features = [
        'composition',
        'has_atmosphere',
        'cleared_orbit'
    ]
    all_features = numerical_features + categorical_features
    X = df_clean[all_features]
    y = df_clean['is_planet']
    print(f"Using {len(df_clean)} objects after cleaning")
    print(f"Features: {all_features}")
    return X, y, numerical_features, categorical_features

def create_pipeline(numerical_features, categorical_features):
    """Create preprocessing and model pipeline"""
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), numerical_features),
            ('cat', OneHotEncoder(drop='first', handle_unknown='ignore'), categorical_features)
        ]
    )
    pipeline = Pipeline([
        ('preprocessor', preprocessor),
        ('classifier', RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            random_state=RANDOM_STATE,
            class_weight='balanced'
        ))
    ])
    return pipeline

def train_model():
    """Main training function"""
    os.makedirs("models", exist_ok=True)
    raw_df = load_kepler_data()
    features_df = create_features(raw_df)
    X, y, numerical_features, categorical_features = preprocess_data(features_df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    pipeline = create_pipeline(numerical_features, categorical_features)
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]
    print("\n=== MODEL EVALUATION ===")
    print("Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['Not Planet', 'Planet']))
    print(f"ROC AUC Score: {roc_auc_score(y_test, y_prob):.4f}")
    joblib.dump(pipeline, MODEL_OUT)
    metadata = {
        'numerical_features': numerical_features,
        'categorical_features': categorical_features,
        'feature_names': list(X.columns),
        'classes': ['not_planet', 'planet'],
        'data_source': 'NASA Kepler Mission'
    }
    with open(LABELS_JSON, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"\nModel saved to: {MODEL_OUT}")
    print(f"Metadata saved to: {LABELS_JSON}")
    return pipeline

if __name__ == "__main__":
    train_model()
