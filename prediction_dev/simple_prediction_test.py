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
    
    # 创建时间序列（未来24小时，每30分钟一个点）
    start_time = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    time_points = pd.date_range(start_time, periods=48, freq='30min')
    
    # 房间列表 - 使用C27房间（与模型训练数据一致）
    rooms = ['C27-G01', 'C27-G02', 'C27-101', 'C27-102', 'C27-201']
    
    # 生成预测数据
    predictions = []
    
    for time_point in time_points:
        for room in rooms:
            # 模拟预测数据
            base_co2 = 450 + np.random.normal(0, 50)
            base_temp = 22 + np.random.normal(0, 2)
            base_humidity = 50 + np.random.normal(0, 10)
            base_occupancy = max(0, np.random.poisson(2))
            
            # 添加时间模式（工作时间更高的CO2和occupancy）
            hour = time_point.hour
            if 9 <= hour <= 17:  # 工作时间
                base_co2 += 200
                base_occupancy += 1
            
            # 周末模式
            if time_point.weekday() >= 5:  # 周末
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
                # 以下字段在当前数据库表中不存在，暂时注释掉
                # 时间特征
                # 'year': time_point.year,
                # 'month': time_point.month,
                # 'day': time_point.day,
                # 'hour': time_point.hour,
                # 'minute': time_point.minute,
                # 'day_of_week': time_point.weekday(),
                # 'is_weekend': time_point.weekday() >= 5,
                # 学术日历特征（模拟）
                # 'academic_term': 'term2',
                # 'academic_week': 30,
                # 'is_study_break': False,
                # 'is_exam_period': False,
                # 'academic_event': 'normal',
                # 节假日特征
                # 'is_public_holiday': False,
                # 'holiday_name': None,
                # 'is_nsw_school_holiday': False,
                # 天气特征（模拟）
                # 'outdoor_temperature': round(base_temp + np.random.normal(0, 5), 2),
                # 'outdoor_humidity': round(base_humidity + np.random.normal(0, 15), 2),
                # 'outdoor_co2': round(350 + np.random.normal(0, 20), 2),
                # 'weather_condition': 'Partly Cloudy',
                # 'wind_speed': round(np.random.uniform(5, 15), 2),
                # 'atmospheric_pressure': round(1013 + np.random.normal(0, 10), 2),
                # 'uv_index': round(np.random.uniform(0, 8), 1),
                # 衍生特征
                # 'temp_indoor_outdoor_diff': round(np.random.normal(0, 2), 2),
                # 'humidity_indoor_outdoor_diff': round(np.random.normal(0, 5), 2),
                # 'co2_indoor_outdoor_diff': round(base_co2 - 350, 2),
                # 分类特征
                # 'time_of_day_category': 'work_hours' if 9 <= hour <= 17 else 'off_hours',
                # 'occupancy_category': 'low' if base_occupancy < 2 else 'medium' if base_occupancy < 5 else 'high'
            }
            
            predictions.append(prediction)
    
    predictions_df = pd.DataFrame(predictions)
    logger.info(f"生成了 {len(predictions_df)} 条预测记录")
    logger.info(f"时间范围: {predictions_df['timeslot'].min()} 到 {predictions_df['timeslot'].max()}")
    logger.info(f"房间数量: {predictions_df['space_identifier'].nunique()}")
    
    return predictions_df

def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("开始测试 TFT 预测数据生成和写入")
    logger.info("=" * 60)
    
    try:
        # 1. 生成测试预测数据
        predictions_df = generate_test_predictions()
        
        # 2. 初始化数据库写入器
        logger.info("初始化数据库写入器...")
        db_writer = PredictionDBWriter()
        
        # 3. 写入预测数据
        logger.info("写入预测数据到数据库...")
        success = db_writer.write_predictions(
            predictions_df=predictions_df,
            prediction_date=datetime.now(),
            prediction_horizon_hours=24,
            clear_existing=True
        )
        
        if success:
            logger.info("✅ 预测数据写入成功")
            
            # 4. 获取并显示摘要
            summary = db_writer.get_prediction_summary()
            if summary:
                logger.info("📊 预测表摘要:")
                basic_stats = summary.get('basic_stats', {})
                logger.info(f"  总记录数: {basic_stats.get('total_records', 0)}")
                logger.info(f"  房间数量: {basic_stats.get('unique_spaces', 0)}")
                logger.info(f"  预测时间范围: {basic_stats.get('earliest_prediction')} 到 {basic_stats.get('latest_prediction')}")
                logger.info(f"  最后预测时间: {basic_stats.get('last_prediction_date')}")
        else:
            logger.error("❌ 预测数据写入失败")
        
        logger.info("=" * 60)
        logger.info("测试完成")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {str(e)}")
        raise

if __name__ == "__main__":
    main()