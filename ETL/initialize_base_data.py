#!/usr/bin/env python3
"""
initialize base data
fill academic calendar and public holidays table
"""
from models import UNSWAcademicCalendar, AustraliaPublicHolidays
from config.database import engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, date
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


def populate_academic_calendar():
    """fill academic calendar data"""
    logger.info("fill UNSW academic calendar data...")

    session = Session()
    try:
        # clear existing data
        session.query(UNSWAcademicCalendar).delete()

        # 2025 academic calendar data
        calendar_data = [
            # Term 1
            (date(2025, 2, 17), 2025, "TERM1", 1,
             False, False, "Term 1 Week 1", "teaching"),
            (date(2025, 2, 24), 2025, "TERM1", 2,
             False, False, "Term 1 Week 2", "teaching"),
            (date(2025, 3, 3), 2025, "TERM1", 3, False,
             False, "Term 1 Week 3", "teaching"),
            (date(2025, 3, 10), 2025, "TERM1", 4,
             False, False, "Term 1 Week 4", "teaching"),
            (date(2025, 3, 17), 2025, "TERM1", 5,
             False, False, "Term 1 Week 5", "teaching"),
            (date(2025, 3, 24), 2025, "TERM1", 6, True,
             False, "Flexibility Week", "flexibility"),
            (date(2025, 3, 31), 2025, "TERM1", 7,
             False, False, "Term 1 Week 7", "teaching"),
            (date(2025, 4, 7), 2025, "TERM1", 8, False,
             False, "Term 1 Week 8", "teaching"),
            (date(2025, 4, 14), 2025, "TERM1", 9,
             False, False, "Term 1 Week 9", "teaching"),
            (date(2025, 4, 21), 2025, "TERM1", 10,
             False, False, "Term 1 Week 10", "teaching"),
            (date(2025, 4, 28), 2025, "TERM1", 11,
             True, False, "Study Period", "study"),
            (date(2025, 5, 5), 2025, "TERM1", 12,
             False, True, "Exam Period Week 1", "exam"),
            (date(2025, 5, 12), 2025, "TERM1", 13,
             False, True, "Exam Period Week 2", "exam"),

            # Term 2
            (date(2025, 6, 2), 2025, "TERM2", 1, False,
             False, "Term 2 Week 1", "teaching"),
            (date(2025, 6, 9), 2025, "TERM2", 2, False,
             False, "Term 2 Week 2", "teaching"),
            (date(2025, 6, 16), 2025, "TERM2", 3,
             False, False, "Term 2 Week 3", "teaching"),
            (date(2025, 6, 23), 2025, "TERM2", 4,
             False, False, "Term 2 Week 4", "teaching"),
            (date(2025, 6, 30), 2025, "TERM2", 5,
             False, False, "Term 2 Week 5", "teaching"),
            (date(2025, 7, 7), 2025, "TERM2", 6, True,
             False, "Flexibility Week", "flexibility"),
            (date(2025, 7, 14), 2025, "TERM2", 7,
             False, False, "Term 2 Week 7", "teaching"),
            (date(2025, 7, 21), 2025, "TERM2", 8,
             False, False, "Term 2 Week 8", "teaching"),
            (date(2025, 7, 28), 2025, "TERM2", 9,
             False, False, "Term 2 Week 9", "teaching"),
            (date(2025, 8, 4), 2025, "TERM2", 10, False,
             False, "Term 2 Week 10", "teaching"),
            (date(2025, 8, 11), 2025, "TERM2", 11,
             True, False, "Study Period", "study"),
            (date(2025, 8, 18), 2025, "TERM2", 12,
             False, True, "Exam Period Week 1", "exam"),
            (date(2025, 8, 25), 2025, "TERM2", 13,
             False, True, "Exam Period Week 2", "exam"),

            # Term 3
            (date(2025, 9, 15), 2025, "TERM3", 1,
             False, False, "Term 3 Week 1", "teaching"),
            (date(2025, 9, 22), 2025, "TERM3", 2,
             False, False, "Term 3 Week 2", "teaching"),
            (date(2025, 9, 29), 2025, "TERM3", 3,
             False, False, "Term 3 Week 3", "teaching"),
            (date(2025, 10, 6), 2025, "TERM3", 4,
             False, False, "Term 3 Week 4", "teaching"),
            (date(2025, 10, 13), 2025, "TERM3", 5,
             False, False, "Term 3 Week 5", "teaching"),
            (date(2025, 10, 20), 2025, "TERM3", 6, True,
             False, "Flexibility Week", "flexibility"),
            (date(2025, 10, 27), 2025, "TERM3", 7,
             False, False, "Term 3 Week 7", "teaching"),
            (date(2025, 11, 3), 2025, "TERM3", 8,
             False, False, "Term 3 Week 8", "teaching"),
            (date(2025, 11, 10), 2025, "TERM3", 9,
             False, False, "Term 3 Week 9", "teaching"),
            (date(2025, 11, 17), 2025, "TERM3", 10,
             False, False, "Term 3 Week 10", "teaching"),
            (date(2025, 11, 24), 2025, "TERM3", 11,
             True, False, "Study Period", "study"),
            (date(2025, 12, 1), 2025, "TERM3", 12,
             False, True, "Exam Period Week 1", "exam"),
            (date(2025, 12, 8), 2025, "TERM3", 13,
             False, True, "Exam Period Week 2", "exam"),
        ]

        for date_val, year, term, week, is_study, is_exam, event, event_type in calendar_data:
            record = UNSWAcademicCalendar(
                date=datetime.combine(date_val, datetime.min.time()),
                academic_year=year,
                term=term,
                week_number=week,
                is_study_break=is_study,
                is_exam_period=is_exam,
                event_name=event,
                event_type=event_type
            )
            session.add(record)

        session.commit()
        count = session.query(UNSWAcademicCalendar).count()
        logger.info(f"academic calendar data filled, {count} records")

    except Exception as e:
        logger.error(f"academic calendar data fill failed: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def populate_public_holidays():
    """fill public holidays data"""
    logger.info("fill Australian public holidays data...")

    session = Session()
    try:
        # clear existing data
        session.query(AustraliaPublicHolidays).delete()

        # 2025 Australian public holidays
        holidays_data = [
            (date(2025, 1, 1), "New Year's Day", "National", True),
            (date(2025, 1, 26), "Australia Day", "National", True),
            (date(2025, 1, 27), "Australia Day Holiday", "National", True),
            (date(2025, 4, 18), "Good Friday", "National", True),
            (date(2025, 4, 19), "Easter Saturday", "National", False),
            (date(2025, 4, 20), "Easter Sunday", "National", False),
            (date(2025, 4, 21), "Easter Monday", "National", True),
            (date(2025, 4, 25), "Anzac Day", "National", True),
            (date(2025, 6, 9), "King's Birthday", "NSW", True),
            (date(2025, 8, 4), "Bank Holiday", "NSW", True),
            (date(2025, 10, 6), "Labour Day", "NSW", True),
            (date(2025, 12, 25), "Christmas Day", "National", True),
            (date(2025, 12, 26), "Boxing Day", "National", True),
        ]

        for date_val, name, holiday_type, is_bank in holidays_data:
            record = AustraliaPublicHolidays(
                date=datetime.combine(date_val, datetime.min.time()),
                holiday_name=name,
                holiday_type=holiday_type,
                is_bank_holiday=is_bank
            )
            session.add(record)

        session.commit()
        count = session.query(AustraliaPublicHolidays).count()
        logger.info(f"public holidays data filled, {count} records")

    except Exception as e:
        logger.error(f"public holidays data fill failed: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def main():
    """main function"""
    logger.info("start initializing base data")

    try:
        populate_academic_calendar()
        populate_public_holidays()
        logger.info("base data initialization completed")
        return True
    except Exception as e:
        logger.error(f"base data initialization failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
