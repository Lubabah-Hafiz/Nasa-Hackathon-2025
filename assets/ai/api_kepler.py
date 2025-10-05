# -*- coding: utf-8 -*-
"""
FastAPI server for Kepler planet classification
POST /predict-object (JSON with object features)
Returns: {"label": "planet" | "not_planet", "probability": float}
"""

import json
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import joblib

MODEL_PATH = "models/kepler_planet_model.pkl"
LABELS_JSON = "models/kepler_labels.json"

app = FastAPI(title="NASA Kepler Planet Classification API")

# Load model and metadata
model = joblib.load(MODEL_PATH)
with open(LABELS_JSON, "r") as f:
    metadata = json.load(f)

class SpaceObject(BaseModel):
    mass_earth_masses: float
    radius_earth_radii: float  
    orbital_period_days: float
    distance_from_star_au: float
    surface_temp_kelvin: float
    composition: str  # "rocky", "gaseous", or "icy"
    has_atmosphere: bool
    cleared_orbit: bool

    class Config:
        schema_extra = {
            "example": {
                "mass_earth_masses": 1.0,
                "radius_earth_radii": 1.0,
                "orbital_period_days": 365.25,
                "distance_from_star_au": 1.0,
                "surface_temp_kelvin": 288.0,
                "composition": "rocky",
                "has_atmosphere": True,
                "cleared_orbit": True
            }
        }

@app.post("/predict-object")
async def predict_object(space_object: SpaceObject):
    try:
        input_data = pd.DataFrame([space_object.dict()])
        feature_names = metadata['feature_names']
        input_data = input_data[feature_names]
        probability = float(model.predict_proba(input_data)[0][1])
        label = "planet" if probability >= 0.5 else "not_planet"
        return {"label": label, "probability": probability}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Prediction error: {str(e)}")

@app.get("/")
async def root():
    return {
        "message": "NASA Kepler Planet Classification API",
        "features": metadata['feature_names'],
        "endpoint": "/predict-object"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
