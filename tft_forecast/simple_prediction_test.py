#!/usr/bin/env python3
"""
Simplified prediction test script
For testing TFT prediction functionality and database writing
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

# Add project path
sys.path.append(os.path.dirname(__file__))

from prediction.db_writer import PredictionDBWriter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_test_predictions():
    """Generate test prediction data"""
    logger.info("Generating test prediction data...")
    
    # Create time series (next 24 hours, one point every 30 minutes)
    start_time = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    time_points = pd.date_range(start_time, periods=48, freq='30min')
    
    # Room list - using C27 rooms (consistent with model training data)
    rooms = ['C27-G01', 'C27-G02', 'C27-101', 'C27-102', 'C27-201']
    
    # Generate prediction data
    predictions = []
    
    for time_point in time_points:
        for room in rooms:
            # Simulate prediction data
            base_co2 = 450 + np.random.normal(0, 50)
            base_temp = 22 + np.random.normal(0, 2)
            base_humidity = 50 + np.random.normal(0, 10)
            base_occupancy = max(0, np.random.poisson(2))
            
            # Add time patterns (higher CO2 and occupancy during work hours)
            hour = time_point.hour
            if 9 <= hour <= 17:  # Working hours
                base_co2 += 200
                base_occupancy += 1
            
            # Weekend pattern
            if time_point.weekday() >= 5:  # Weekend
                base_co2 *= 0.7
                base_occupancy *= 0.3
            
            prediction = {
                'timeslot': time_point,
                'space_identifier': room,
                'level': 'G' if 'G' in room else room.split('-')[2][0] if len(room.split('-')) > 2 else '1',
                'building_identifier': 'C27',
                'co2': round(base_co2, 2),
                'temperature': round(base_temp, 2),
                'humidity': round(base_humidity, 2),
                'occupancy': int(base_occupancy),
                # Following fields don't exist in current database table, commented out temporarily
                # Time features
                # 'year': time_point.year,
                # 'month': time_point.month,
                # 'day': time_point.day,
                # 'hour': time_point.hour,
                # 'minute': time_point.minute,
                # 'day_of_week': time_point.weekday(),
                # 'is_weekend': time_point.weekday() >= 5,
                # Academic calendar features (simulated)
                # 'academic_term': 'term2',
                # 'academic_week': 30,
                # 'is_study_break': False,
                # 'is_exam_period': False,
                # 'academic_event': 'normal',
                # Holiday features
                # 'is_public_holiday': False,
                # 'holiday_name': None,
                # 'is_nsw_school_holiday': False,
                # Weather features (simulated)
                # 'outdoor_temperature': round(base_temp + np.random.normal(0, 5), 2),
                # 'outdoor_humidity': round(base_humidity + np.random.normal(0, 15), 2),
                # 'outdoor_co2': round(350 + np.random.normal(0, 20), 2),
                # 'weather_condition': 'Partly Cloudy',
                # 'wind_speed': round(np.random.uniform(5, 15), 2),
                # 'atmospheric_pressure': round(1013 + np.random.normal(0, 10), 2),
                # 'uv_index': round(np.random.uniform(0, 8), 1),
                # Derived features
                # 'temp_indoor_outdoor_diff': round(np.random.normal(0, 2), 2),
                # 'humidity_indoor_outdoor_diff': round(np.random.normal(0, 5), 2),
                # 'co2_indoor_outdoor_diff': round(base_co2 - 350, 2),
                # Categorical features
                # 'time_of_day_category': 'work_hours' if 9 <= hour <= 17 else 'off_hours',
                # 'occupancy_category': 'low' if base_occupancy < 2 else 'medium' if base_occupancy < 5 else 'high'
            }
            
            predictions.append(prediction)
    
    predictions_df = pd.DataFrame(predictions)
    logger.info(f"Generated {len(predictions_df)} prediction records")
    logger.info(f"Time range: {predictions_df['timeslot'].min()} to {predictions_df['timeslot'].max()}")
    logger.info(f"Number of rooms: {predictions_df['space_identifier'].nunique()}")
    
    return predictions_df

def main():
    """Main function"""
    logger.info("=" * 60)
    logger.info("Starting TFT prediction data generation and writing test")
    logger.info("=" * 60)
    
    try:
        # 1. Generate test prediction data
        predictions_df = generate_test_predictions()
        
        # 2. Initialize database writer
        logger.info("Initializing database writer...")
        db_writer = PredictionDBWriter()
        
        # 3. Write prediction data
        logger.info("Writing prediction data to database...")
        success = db_writer.write_predictions(
            predictions_df=predictions_df,
            prediction_date=datetime.now(),
            prediction_horizon_hours=24,
            clear_existing=True
        )
        
        if success:
            logger.info("Prediction data written successfully")
            
            # 4. Get and display summary
            summary = db_writer.get_prediction_summary()
            if summary:
                logger.info("Prediction table summary:")
                basic_stats = summary.get('basic_stats', {})
                logger.info(f"  Total records: {basic_stats.get('total_records', 0)}")
                logger.info(f"  Number of rooms: {basic_stats.get('unique_spaces', 0)}")
                logger.info(f"  Prediction time range: {basic_stats.get('earliest_prediction')} to {basic_stats.get('latest_prediction')}")
                logger.info(f"  Last prediction time: {basic_stats.get('last_prediction_date')}")
        else:
            logger.error("Failed to write prediction data")
        
        logger.info("=" * 60)
        logger.info("Test completed")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Error occurred during testing: {str(e)}")
        raise

if __name__ == "__main__":
    main()