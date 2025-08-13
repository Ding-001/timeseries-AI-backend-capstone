#!/usr/bin/env python3
"""
UNSW学术日历服务
"""
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class AcademicCalendarService:
    """UNSW学术日历服务"""
    
    def __init__(self):
        # UNSW学期安排（官方日期）
        self.academic_calendar = {
            2024: {
                'term1': {
                    'start': date(2024, 2, 19),
                    'end': date(2024, 5, 17),
                    'flexibility_week': (date(2024, 3, 25), date(2024, 3, 31)),
                    'study_period': (date(2024, 4, 29), date(2024, 5, 3)),
                    'exam_period': (date(2024, 5, 6), date(2024, 5, 17))
                },
                'term2': {
                    'start': date(2024, 6, 3),
                    'end': date(2024, 8, 30),
                    'flexibility_week': (date(2024, 7, 8), date(2024, 7, 14)),
                    'study_period': (date(2024, 8, 12), date(2024, 8, 16)),
                    'exam_period': (date(2024, 8, 19), date(2024, 8, 30))
                },
                'term3': {
                    'start': date(2024, 9, 16),
                    'end': date(2024, 12, 13),
                    'flexibility_week': (date(2024, 10, 21), date(2024, 10, 27)),
                    'study_period': (date(2024, 11, 25), date(2024, 11, 29)),
                    'exam_period': (date(2024, 12, 2), date(2024, 12, 13))
                },
                'summer': {
                    'start': date(2024, 1, 8),
                    'end': date(2024, 2, 12),
                    'exam_period': (date(2024, 2, 10), date(2024, 2, 12))
                }
            },
            2025: {
                'term1': {
                    'start': date(2025, 2, 17),
                    'end': date(2025, 5, 15),
                    'flexibility_week': (date(2025, 3, 24), date(2025, 3, 30)),
                    'study_period': (date(2025, 4, 26), date(2025, 5, 1)),
                    'exam_period': (date(2025, 5, 2), date(2025, 5, 15))
                },
                'term2': {
                    'start': date(2025, 6, 2),
                    'end': date(2025, 8, 28),
                    'flexibility_week': (date(2025, 7, 7), date(2025, 7, 13)),
                    'study_period': (date(2025, 8, 9), date(2025, 8, 14)),
                    'exam_period': (date(2025, 8, 15), date(2025, 8, 28))
                },
                'term3': {
                    'start': date(2025, 9, 15),
                    'end': date(2025, 12, 11),
                    'flexibility_week': (date(2025, 10, 20), date(2025, 10, 26)),
                    'study_period': (date(2025, 11, 22), date(2025, 11, 27)),
                    'exam_period': (date(2025, 11, 28), date(2025, 12, 11))
                },
                'summer': {
                    'start': date(2025, 1, 6),
                    'end': date(2025, 2, 10),
                    'exam_period': (date(2025, 2, 8), date(2025, 2, 10))
                }
            }
        }
        
        # 重要学校事件
        self.academic_events = {
            2025: [
                (date(2025, 2, 10), date(2025, 2, 14), "O-Week T1", "orientation"),
                (date(2025, 5, 26), date(2025, 5, 30), "O-Week T2", "orientation"),
                (date(2025, 9, 8), date(2025, 9, 12), "O-Week T3", "orientation"),
                (date(2024, 12, 24), date(2025, 1, 5), "University Shutdown", "break"),
            ]
        }
    
    def get_calendar_data(self, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """
        获取指定时间的学术日历数据
        """
        try:
            target_date = timestamp.date()
            year = target_date.year
            
            if year not in self.academic_calendar:
                logger.warning(f"年份 {year} 的学术日历数据不可用")
                return None
            
            calendar_data = {
                'term': 'NON_TERM',  # 默认为非学期期间
                'week_number': None,
                'is_study_break': False,
                'is_exam_period': False,
                'event_name': 'NO_EVENT',  # 默认无事件
                'event_type': None
            }
            
            # 确定学期或假期类型
            year_data = self.academic_calendar[year]
            in_term = False
            
            for term_name, term_data in year_data.items():
                if term_data['start'] <= target_date <= term_data['end']:
                    calendar_data['term'] = term_name.upper()
                    in_term = True
                    
                    # 计算周数
                    days_from_start = (target_date - term_data['start']).days
                    calendar_data['week_number'] = (days_from_start // 7) + 1
                    
                    # 检查是否为flexibility week (类似study break)
                    if 'flexibility_week' in term_data:
                        flexibility_start, flexibility_end = term_data['flexibility_week']
                        if flexibility_start <= target_date <= flexibility_end:
                            calendar_data['is_study_break'] = True
                    
                    # 检查是否为study period
                    if 'study_period' in term_data:
                        study_start, study_end = term_data['study_period']
                        if study_start <= target_date <= study_end:
                            calendar_data['is_study_break'] = True
                    
                    # 检查是否为考试周
                    exam_start, exam_end = term_data['exam_period']
                    if exam_start <= target_date <= exam_end:
                        calendar_data['is_exam_period'] = True
                    
                    break
            
            # 如果不在主要学期内，确定具体的假期类型
            if not in_term:
                # 检查是否为summer term
                if 'summer' in year_data:
                    summer_data = year_data['summer']
                    if summer_data['start'] <= target_date <= summer_data['end']:
                        calendar_data['term'] = 'SUMMER'
                        days_from_start = (target_date - summer_data['start']).days
                        calendar_data['week_number'] = (days_from_start // 7) + 1
                        
                        # 检查是否为summer term考试
                        if 'exam_period' in summer_data:
                            exam_start, exam_end = summer_data['exam_period']
                            if exam_start <= target_date <= exam_end:
                                calendar_data['is_exam_period'] = True
                        in_term = True
                
                # 如果仍不在任何学期内，判断是暑假还是学期间隔
                if not in_term:
                    if (target_date < date(year, 2, 10) and target_date > date(year, 1, 5)) or target_date > date(year, 12, 11):
                        calendar_data['term'] = 'SUMMER_BREAK'
                    else:
                        calendar_data['term'] = 'INTER_TERM_BREAK'
            
            # 检查特殊事件
            if year in self.academic_events:
                for event_start, event_end, event_name, event_type in self.academic_events[year]:
                    if event_start <= target_date <= event_end:
                        calendar_data['event_name'] = event_name
                        calendar_data['event_type'] = event_type
                        break
            
            return calendar_data
            
        except Exception as e:
            logger.error(f"获取学术日历数据时出错: {str(e)}")
            return None
    
    def is_teaching_period(self, timestamp: datetime) -> bool:
        """
        检查是否为教学期间
        """
        calendar_data = self.get_calendar_data(timestamp)
        if not calendar_data:
            return False
        
        return (calendar_data['term'] is not None and 
                not calendar_data['is_study_break'] and 
                not calendar_data['is_exam_period'])
    
    def get_term_info(self, timestamp: datetime) -> Optional[str]:
        """
        获取学期信息
        """
        calendar_data = self.get_calendar_data(timestamp)
        return calendar_data['term'] if calendar_data else None