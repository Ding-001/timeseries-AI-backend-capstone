#!/usr/bin/env python3
"""
澳洲节假日数据服务
"""
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class HolidaysService:
    """澳洲节假日服务"""
    
    def __init__(self):
        # 澳洲公共假期数据（2025年完整版）
        self.public_holidays = {
            2025: [
                # 全国性假期
                (date(2025, 1, 1), "New Year's Day", "National"),
                (date(2025, 1, 26), "Australia Day", "National"),  # 修正：1月26日，不是27日
                (date(2025, 4, 18), "Good Friday", "National"),
                (date(2025, 4, 19), "Easter Saturday", "National"),
                (date(2025, 4, 20), "Easter Sunday", "National"),
                (date(2025, 4, 21), "Easter Monday", "National"),
                (date(2025, 4, 25), "Anzac Day", "National"),
                (date(2025, 12, 25), "Christmas Day", "National"),
                (date(2025, 12, 26), "Boxing Day", "National"),
                
                # NSW特定假期
                (date(2025, 6, 9), "King's Birthday", "NSW"),  # 修正：King's Birthday，不是Queen's
                (date(2025, 10, 6), "Labour Day", "NSW"),
                
                # 可能遗漏的假期（当Australia Day/Anzac Day在周末时的补假）
                # 2025年1月26日是星期日，所以1月27日是补假
                (date(2025, 1, 27), "Australia Day Holiday", "National"),
                
                # Bank Holiday (NSW August银行假期) - 需要确认2025年日期
                (date(2025, 8, 4), "Bank Holiday", "NSW"),
            ]
        }
        
        # NSW学校假期（2025年示例）
        self.school_holidays = {
            2025: [
                (date(2025, 1, 1), date(2025, 1, 31), "Summer Holidays"),
                (date(2025, 4, 11), date(2025, 4, 28), "Autumn Holidays"),
                (date(2025, 7, 4), date(2025, 7, 21), "Winter Holidays"),
                (date(2025, 9, 26), date(2025, 10, 13), "Spring Holidays"),
                (date(2025, 12, 18), date(2025, 12, 31), "Summer Holidays"),
            ]
        }
    
    def get_holiday_data(self, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """
        获取指定时间的节假日数据
        """
        try:
            target_date = timestamp.date()
            year = target_date.year
            
            holiday_data = {
                'is_holiday': False,
                'holiday_name': 'NORMAL_DAY',  # 默认为普通日子
                'holiday_type': None,
                'is_school_holiday': False,
                'school_holiday_name': None
            }
            
            # 检查公共假期
            if year in self.public_holidays:
                for holiday_date, holiday_name, holiday_type in self.public_holidays[year]:
                    if holiday_date == target_date:
                        holiday_data['is_holiday'] = True
                        holiday_data['holiday_name'] = holiday_name  # 覆盖默认值
                        holiday_data['holiday_type'] = holiday_type
                        break
            
            # 检查学校假期
            if year in self.school_holidays:
                for start_date, end_date, holiday_name in self.school_holidays[year]:
                    if start_date <= target_date <= end_date:
                        holiday_data['is_school_holiday'] = True
                        holiday_data['school_holiday_name'] = holiday_name
                        break
            
            return holiday_data
            
        except Exception as e:
            logger.error(f"获取节假日数据时出错: {str(e)}")
            return None
    
    def is_public_holiday(self, timestamp: datetime) -> bool:
        """
        检查是否为公共假期
        """
        holiday_data = self.get_holiday_data(timestamp)
        return holiday_data['is_holiday'] if holiday_data else False
    
    def is_school_holiday(self, timestamp: datetime) -> bool:
        """
        检查是否为学校假期
        """
        holiday_data = self.get_holiday_data(timestamp)
        return holiday_data['is_school_holiday'] if holiday_data else False
    
    def get_next_holiday(self, from_date: datetime) -> Optional[Dict[str, Any]]:
        """
        获取下一个节假日
        """
        target_date = from_date.date()
        year = target_date.year
        
        if year not in self.public_holidays:
            return None
        
        for holiday_date, holiday_name, holiday_type in self.public_holidays[year]:
            if holiday_date > target_date:
                return {
                    'date': holiday_date,
                    'name': holiday_name,
                    'type': holiday_type,
                    'days_until': (holiday_date - target_date).days
                }
        
        # 如果当年没有更多假期，查看下一年
        next_year = year + 1
        if next_year in self.public_holidays and self.public_holidays[next_year]:
            first_holiday = self.public_holidays[next_year][0]
            return {
                'date': first_holiday[0],
                'name': first_holiday[1],
                'type': first_holiday[2],
                'days_until': (first_holiday[0] - target_date).days
            }
        
        return None