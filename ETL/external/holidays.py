#!/usr/bin/env python3
"""
Australian holidays data service
"""
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class HolidaysService:
    """Australian holidays service"""
    
    def __init__(self):
        # Australian public holiday data (2025 full version)
        self.public_holidays = {
            2025: [
                # national holidays
                (date(2025, 1, 1), "New Year's Day", "National"),
                (date(2025, 1, 26), "Australia Day", "National"),  # corrected: 1月26日，不是27日
                (date(2025, 4, 18), "Good Friday", "National"),
                (date(2025, 4, 19), "Easter Saturday", "National"),
                (date(2025, 4, 20), "Easter Sunday", "National"),
                (date(2025, 4, 21), "Easter Monday", "National"),
                (date(2025, 4, 25), "Anzac Day", "National"),
                (date(2025, 12, 25), "Christmas Day", "National"),
                (date(2025, 12, 26), "Boxing Day", "National"),
                
                # NSW specific holidays
                (date(2025, 6, 9), "King's Birthday", "NSW"),  # corrected: King's Birthday, not Queen's
                (date(2025, 10, 6), "Labour Day", "NSW"),
                
                # possible missed holidays (when Australia Day/Anzac Day falls on a weekend)
                
                (date(2025, 1, 27), "Australia Day Holiday", "National"),
                
                # Bank Holiday (NSW August bank holiday) - need to confirm 2025 date
                (date(2025, 8, 4), "Bank Holiday", "NSW"),
            ]
        }
        
        # NSW school holidays (2025 example)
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
        get holiday data for a given timestamp
        """
        try:
            target_date = timestamp.date()
            year = target_date.year
            
            holiday_data = {
                'is_holiday': False,
                'holiday_name': 'NORMAL_DAY',  # default to normal day
                'holiday_type': None,
                'is_school_holiday': False,
                'school_holiday_name': None
            }
            
            # check public holidays
            if year in self.public_holidays:
                for holiday_date, holiday_name, holiday_type in self.public_holidays[year]:
                    if holiday_date == target_date:
                        holiday_data['is_holiday'] = True
                        holiday_data['holiday_name'] = holiday_name  # 覆盖默认值
                        holiday_data['holiday_type'] = holiday_type
                        break
            
            # check school holidays
            if year in self.school_holidays:
                for start_date, end_date, holiday_name in self.school_holidays[year]:
                    if start_date <= target_date <= end_date:
                        holiday_data['is_school_holiday'] = True
                        holiday_data['school_holiday_name'] = holiday_name
                        break
            
            return holiday_data
            
        except Exception as e:
            logger.error(f"error getting holiday data: {str(e)}")
            return None
    
    def is_public_holiday(self, timestamp: datetime) -> bool:
        """
        check if it is a public holiday
        """
        holiday_data = self.get_holiday_data(timestamp)
        return holiday_data['is_holiday'] if holiday_data else False
    
    def is_school_holiday(self, timestamp: datetime) -> bool:
        """
        check if it is a school holiday
        """
        holiday_data = self.get_holiday_data(timestamp)
        return holiday_data['is_school_holiday'] if holiday_data else False
    
    def get_next_holiday(self, from_date: datetime) -> Optional[Dict[str, Any]]:
        """
        get the next holiday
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
        
        # if there are no more holidays in the current year, check the next year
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