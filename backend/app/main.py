import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sklearn.ensemble import RandomForestClassifier
from typing import List, Dict, Any

# Import our custom modules
from app.models import (
    PredictionRequest, 
    PredictionResponseItem, 
    DriverResponseItem
)
from app.services import (
    load_model_and_data,
    get_races_for_year,
    get_drivers_for_race,
    predict_podium
)

# --- App & Global State ---

# Create the FastAPI app instance
app = FastAPI(
    title="F1 Podium Predictor API",
    description="API to predict F1 podium finishes based on historical data.",
    version="1.0.0"
)

# Allow our React frontend (running on localhost:3000) to make requests
origins = [
    "*",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, 
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],
)

# Create global variables to hold our model and data
# These will be loaded once when the app starts
f1_model: RandomForestClassifier
master_data: pd.DataFrame

# --- Startup Event ---

@app.on_event("startup")
def startup_event():
    """
    On app startup, load the model and master data into memory.
    This is much more efficient than loading them for every request.
    """
    global f1_model, master_data
    print("Loading F1 model and data...")
    f1_model, master_data = load_model_and_data()
    print("Model and data loaded successfully.")

# --- API Endpoints ---

@app.get("/api/races", response_model=List[str])
def api_get_races(year: int = Query(..., description="The year to get races for.")):
    """
    Endpoint to get a list of race names for a given year.
    """
    try:
        races = get_races_for_year(master_data, year)
        if not races:
            raise HTTPException(status_code=404, detail=f"No races found for the year {year}")
        return races
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/drivers", response_model=List[DriverResponseItem])
def api_get_drivers(
    year: int = Query(..., description="The year of the race."),
    race_name: str = Query(..., description="The name of the race.")
):
    """
    Endpoint to get a list of drivers and their constructors for a specific race.
    """
    try:
        drivers = get_drivers_for_race(master_data, year, race_name)
        if not drivers:
            raise HTTPException(status_code=404, detail=f"No drivers found for {race_name} in {year}")
        return drivers
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/predict", response_model=List[PredictionResponseItem])
def api_predict_podium(request: PredictionRequest):
    """
    Endpoint to predict podium probabilities for a given race and grid.
    """
    try:
        predictions = predict_podium(
            model=f1_model,
            df_final=master_data,
            race_year=request.race_year,
            race_name=request.race_name,
            custom_grid_inputs=request.custom_grid_inputs
        )
        return predictions
    except ValueError as ve:
        # This catches errors we raised, like "No data found"
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        # This catches any other unexpected server errors
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")

# Health check endpoint
@app.get("/")
def read_root():
    return {"status": "F1 Predictor API is running!"}