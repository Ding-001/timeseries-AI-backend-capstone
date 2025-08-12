"""
Data processing configuration file
Feature configuration based on PostgreSQL wide table
"""

import os

# Feature config - based on 39 fields in iaq_wide_v2 table
FEATURE_CONFIG = {
    # Target variables (4 vars)
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
    
    # Time features (as known_reals - known during prediction)
    "time_features": [
        "hour", "minute", "day_of_week", "is_weekend"
    ],
    
    # Academic calendar features (as known_categoricals - known during prediction)
    "academic_features": [
        "academic_term",        # term1/term2/summer/break
        "academic_event",       # exam/study_break/normal
    ],
    
    # Holiday features (as known_categoricals - known during prediction)
    "holiday_features": [
        "is_public_holiday",    # boolean to categorical
        "is_nsw_school_holiday", # boolean to categorical
    ],
    
    # Weather features (as known_reals - available through weather forecast)
    "weather_features": [
        "outdoor_temperature", "outdoor_humidity", "outdoor_co2",
        "wind_speed", "atmospheric_pressure", "uv_index"
    ],
    
    # Static features (don't change over time)
    "static_features": [
        "space_identifier", "level", "building_identifier"
    ],
    
    # Optional derived features
    "derived_features": [
        "temp_indoor_outdoor_diff",
        "humidity_indoor_outdoor_diff", 
        "co2_indoor_outdoor_diff"
    ]
}

# Database configuration
DATABASE_CONFIG = {
    "host": os.getenv("POSTGRES_SERVER", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", 5432)),
    "database": os.getenv("POSTGRES_DB", "app"), 
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", "changethis"),
    "table_name": "iaq_wide_v2",
    "prediction_table": "iaq_predictions_v2"
}

# Data quality check configuration
QUALITY_CONFIG = {
    "missing_threshold": 0.05,  # Missing value ratio threshold
    "outlier_method": "iqr",    # Outlier detection method
    "outlier_threshold": 3.0,   # Outlier threshold
    
    # Data range check
    "value_ranges": {
        "co2": (300, 2000),
        "temperature": (15, 30),
        "humidity": (20, 90),
        "occupancy": (0, 100)
    },
    
    # Time continuity check
    "time_gap_threshold": 2,    # max allowed time gap (hours)
    "min_sequence_length": 1440, # min sequence length (hours)
}