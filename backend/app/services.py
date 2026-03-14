import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from typing import List, Dict, Tuple, Any, Optional
import os
import warnings

# --- File Path Constants ---
# Use relative paths from the backend root where FastAPI will run
MODEL_FILE_NAME = "models/f1_podium_model.joblib"
DATA_CACHE_FILE = "models/f1_master_data.parquet"

# All data files are now in the 'data/' folder
REQUIRED_FILES = {
    "results": "data/results.csv",
    "races": "data/races.csv",
    "drivers": "data/drivers.csv",
    "constructors": "data/constructors.csv"
}

# --- Feature & Model Constants ---
FEATURE_COLUMNS = [
    'grid',
    'last_season_driver_pct',
    'last_season_constructor_pct',
    'this_season_driver_pct',
    'this_season_constructor_pct'
]
TRAIN_TEST_SPLIT_YEAR = 2018
DATA_START_YEAR = 1983

# --- Private Helper Functions (Data Loading & Feature Engineering) ---
# (These are identical to your original code, just with new file paths)

def _load_dataframes() -> pd.DataFrame:
    try:
        data = {name: pd.read_csv(path) for name, path in REQUIRED_FILES.items()}
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"Error: {e.filename} not found. "
            f"Ensure all required CSVs are in the 'backend/data/' directory."
        )

    drivers_slim = data['drivers'][['driverId', 'forename', 'surname']]
    drivers_slim['driver_name'] = drivers_slim['forename'] + ' ' + drivers_slim['surname']
    
    constructors_slim = data['constructors'][['constructorId', 'name']].rename(
        columns={'name': 'constructor_name'}
    )

    races_slim = data['races'][['raceId', 'year', 'round', 'name']].rename(
        columns={'name': 'race_name'}
    )
    results_slim = data['results'][['raceId', 'driverId', 'constructorId', 'grid', 'positionOrder']]

    df = pd.merge(results_slim, races_slim, on='raceId', how='left')
    df = pd.merge(df, drivers_slim[['driverId', 'driver_name']], on='driverId', how='left')
    df = pd.merge(df, constructors_slim, on='constructorId', how='left')

    return df

def _engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df['podium_finish'] = (df['positionOrder'] <= 3).astype(int)
    df = df.sort_values(by=['year', 'round']).reset_index(drop=True)

    # Last Season's Performance
    yearly_driver_stats = df.groupby(['year', 'driverId'])['podium_finish'].mean().reset_index()
    yearly_constructor_stats = df.groupby(['year', 'constructorId'])['podium_finish'].mean().reset_index()

    yearly_driver_stats['last_season_driver_pct'] = yearly_driver_stats.groupby('driverId')['podium_finish'].shift(1)
    yearly_constructor_stats['last_season_constructor_pct'] = yearly_constructor_stats.groupby('constructorId')['podium_finish'].shift(1)

    df = pd.merge(df, yearly_driver_stats[['year', 'driverId', 'last_season_driver_pct']], on=['year', 'driverId'], how='left')
    df = pd.merge(df, yearly_constructor_stats[['year', 'constructorId', 'last_season_constructor_pct']], on=['year', 'constructorId'], how='left')

    # Current Season's Performance
    driver_rolling_pct = df.groupby(['year', 'driverId'])['podium_finish'].apply(lambda x: x.shift(1).expanding().mean())
    constructor_rolling_pct = df.groupby(['year', 'constructorId'])['podium_finish'].apply(lambda x: x.shift(1).expanding().mean())

    df['this_season_driver_pct'] = driver_rolling_pct.values
    df['this_season_constructor_pct'] = constructor_rolling_pct.values
    
    features_to_fill = [
        'last_season_driver_pct', 'last_season_constructor_pct',
        'this_season_driver_pct', 'this_season_constructor_pct'
    ]
    df[features_to_fill] = df[features_to_fill].fillna(0)

    return df[df['year'] >= DATA_START_YEAR].copy()

def _get_master_dataframe() -> pd.DataFrame:
    """Consolidated function to load and process all data."""
    df = _load_dataframes()
    df_final = _engineer_features(df)
    return df_final

def _train_model(df_final: pd.DataFrame) -> Tuple[RandomForestClassifier, float]:
    """Trains the model and returns it, along with its test score."""
    X = df_final[FEATURE_COLUMNS]
    y = df_final['podium_finish']

    train_mask = (df_final['year'] <= TRAIN_TEST_SPLIT_YEAR)
    test_mask = (df_final['year'] > TRAIN_TEST_SPLIT_YEAR)

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
        class_weight='balanced',
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    score = 0.0
    if not X_test.empty:
        y_proba = model.predict_proba(X_test)[:, 1]
        score = roc_auc_score(y_test, y_proba)

    return model, score

# --- Public Service Functions (Called by API endpoints) ---

def load_model_and_data() -> Tuple[RandomForestClassifier, pd.DataFrame]:
    """
    Loads the ML model and master data.
    If cache or model doesn't exist, it trains a new one.
    This should be called once when the FastAPI app starts.
    """
    try:
        model = joblib.load(MODEL_FILE_NAME)
        df_final = pd.read_parquet(DATA_CACHE_FILE)
        print("F1 Model: Loaded model and data from cache.")
    except FileNotFoundError:
        print("F1 Model: No cache found. Training new model...")
        df_final = _get_master_dataframe()
        model, score = _train_model(df_final)
        
        print(f"F1 Model: New model trained. Test AUC-ROC Score: {score:.4f}")
        
        # Ensure 'models' directory exists
        os.makedirs('models', exist_ok=True)
        
        joblib.dump(model, MODEL_FILE_NAME)
        df_final.to_parquet(DATA_CACHE_FILE)
        print(f"F1 Model: Model saved to {MODEL_FILE_NAME}")
        print(f"F1 Model: Data cache saved to {DATA_CACHE_FILE}")

    return model, df_final

def get_races_for_year(df_final: pd.DataFrame, year: int) -> List[str]:
    """Returns a sorted list of unique race names for a given year."""
    if year not in df_final['year'].unique():
        return []
    races = df_final[df_final['year'] == year]['race_name'].unique()
    races.sort()
    return list(races)

def get_drivers_for_race(df_final: pd.DataFrame, race_year: int, race_name: str) -> List[Dict[str, str]]:
    """
    Returns a sorted list of drivers and their constructors for a specific race.
    (Modified to return dicts for the API)
    """
    race_df = df_final[
        (df_final['year'] == race_year) & 
        (df_final['race_name'] == race_name)
    ]
    
    # Get unique driver/constructor pairs
    drivers_df = race_df[['driver_name', 'constructor_name']].drop_duplicates().sort_values(by='driver_name')
    
    return drivers_df.to_dict('records')

def predict_podium(
    model: RandomForestClassifier, 
    df_final: pd.DataFrame, 
    race_year: int, 
    race_name: str, 
    custom_grid_inputs: Dict[str, int]
) -> List[Dict[str, Any]]:
    """
    Predicts podium probability using user-provided grid positions.
    Returns a sorted list of prediction dictionaries.
    """
    race_data = df_final[
        (df_final['year'] == race_year) & 
        (df_final['race_name'] == race_name)
    ].copy()

    if race_data.empty:
        raise ValueError(f"No data found for Year={race_year}, Race='{race_name}'.")

    # Get unique entries per driver for this race
    # (A driver might have multiple entries, e.g., if data is malformed)
    # We take the first entry as the base for prediction
    race_data = race_data.drop_duplicates(subset=['driver_name'])

    race_data['grid'] = race_data['driver_name'].map(custom_grid_inputs)
    
    missing_drivers = race_data[race_data['grid'].isnull()]['driver_name'].tolist()
    if missing_drivers:
        print(f"Warning: No grid input provided for: {missing_drivers}")
        race_data = race_data.dropna(subset=['grid'])
        
    if race_data.empty:
        raise ValueError("No drivers left to predict after matching grid inputs.")

    X_predict = race_data[FEATURE_COLUMNS]
    output_df = race_data[['driver_name', 'constructor_name', 'grid']].copy()

    podium_probabilities = model.predict_proba(X_predict)[:, 1]
    
    output_df['podium_probability'] = podium_probabilities
    final_ranking = output_df.sort_values(by='podium_probability', ascending=False)
    
    return final_ranking.to_dict('records')