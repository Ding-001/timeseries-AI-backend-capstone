# timezone conversion utils

import datetime
from typing import List, Dict, Any, Optional
import pytz


def convert_utc_to_sydney(utc_dt: datetime.datetime) -> datetime.datetime:
    """
    convert UTC time to Sydney time

    Args:
        utc_dt: UTC time datetime object

    Returns:
        converted Sydney time datetime object
    """
    if utc_dt is None:
        return None

    # set timezone information
    sydney_tz = pytz.timezone('Australia/Sydney')
    utc_tz = pytz.UTC

    # if the input datetime has no timezone information, assume it is UTC
    if utc_dt.tzinfo is None:
        utc_dt = utc_tz.localize(utc_dt)
    elif utc_dt.tzinfo != utc_tz:
        # if there is other timezone information, convert to UTC first
        utc_dt = utc_dt.astimezone(utc_tz)

    # convert to Sydney time
    sydney_dt = utc_dt.astimezone(sydney_tz)
    return sydney_dt


def format_sydney_time(sydney_dt: datetime.datetime) -> str:
    """
    format Sydney time to user-friendly string

    Args:
        sydney_dt: Sydney time datetime object

    Returns:
        formatted time string
    """
    if sydney_dt is None:
        return "N/A"

    # format to: 2025-01-01 00:15:00 AEDT
    return sydney_dt.strftime('%Y-%m-%d %H:%M:%S %Z')


def process_sql_result_timezone(sql_result: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    process SQL query results, convert all time fields to Sydney time

    Args:
        sql_result: SQL query results list

    Returns:
        processed results list, time fields converted to Sydney time string
    """
    if not sql_result:
        return sql_result

    processed_result = []

    for row in sql_result:
        processed_row = {}

        for key, value in row.items():
            # check if it is a time field
            if key in ['ts', 'created_at', 'timeslot'] and isinstance(value, datetime.datetime):
                # convert to Sydney time and format to string
                sydney_time = convert_utc_to_sydney(value)
                processed_row[key] = format_sydney_time(sydney_time)
            else:
                # non-time fields remain the same
                processed_row[key] = value

        processed_result.append(processed_row)

    return processed_result
