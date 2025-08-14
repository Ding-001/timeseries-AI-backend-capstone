"""
Data processing configuration file
Feature configuration based on PostgreSQL wide table
"""

import os

# feature configuration - based on 39 fields in iaq_wide_v2 table
FEATURE_CONFIG = {
    # Target variables (4)
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
    
    # Time features (known_reals - known at prediction time)
    "time_features": [
        "hour", "minute", "day_of_week", "is_weekend"
    ],
    
    # academic calendar features (as known_categoricals - known at prediction time)
    "academic_features": [
        "academic_term",        # term1/term2/summer/break
        "academic_event",       # exam/study_break/normal
    ],
    
    # holiday features (as known_categoricals - known at prediction time)
    "holiday_features": [
        "is_public_holiday",    # boolean to categorical
        "is_nsw_school_holiday", # boolean to categorical
    ],
    
    # weather features (as known_reals - obtainable through weather forecast at prediction time)
    "weather_features": [
        "outdoor_temperature", "outdoor_humidity", "outdoor_co2",
        "wind_speed", "atmospheric_pressure", "uv_index"
    ],
    
    # static features (do not change over time)
    "static_features": [
        "space_identifier", "level", "building_identifier"
    ],
    
    # optional derived features
    "derived_features": [
        "temp_indoor_outdoor_diff",
        "humidity_indoor_outdoor_diff", 
        "co2_indoor_outdoor_diff"
    ]
}

# database configuration
DATABASE_CONFIG = {
    "host": os.getenv("POSTGRES_SERVER", "9900-db-1"),
    "port": int(os.getenv("POSTGRES_PORT", 5432)),
    "database": os.getenv("POSTGRES_DB", "app"), 
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", "changethis"),
    "table_name": "iaq_wide_v2",
    "prediction_table": "iaq_predictions_v2"
}

# data quality check configuration
QUALITY_CONFIG = {
    "missing_threshold": 0.05,  # missing value ratio threshold
    "outlier_method": "iqr",    # outlier detection method
    "outlier_threshold": 3.0,   # outlier threshold
    
    # data range check
    "value_ranges": {
        "co2": (300, 2000),
        "temperature": (15, 30),
        "humidity": (20, 90),
        "occupancy": (0, 100)
    },
    
    # time continuity check
    "time_gap_threshold": 2,    # maximum allowed time gap (hours)
    "min_sequence_length": 1440, # minimum sequence length (hours)
}