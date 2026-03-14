from pydantic import BaseModel
from typing import Dict, List, Any

# Pydantic models define the shape of our API data
# This ensures data is valid before it even hits our logic

# 1. This model defines the JSON body our frontend
# MUST send when calling POST /api/predict
class PredictionRequest(BaseModel):
    race_year: int
    race_name: str
    custom_grid_inputs: Dict[str, int] # e.g., {"Max Verstappen": 1, ...}

# 2. This model defines a single driver's entry
# in the list that our API sends back
class PredictionResponseItem(BaseModel):
    driver_name: str
    constructor_name: str
    grid: int
    podium_probability: float

# 3. This model defines the
# full API response for GET /api/drivers
class DriverResponseItem(BaseModel):
    driver_name: str
    constructor_name: str