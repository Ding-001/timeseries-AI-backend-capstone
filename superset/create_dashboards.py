#!/usr/bin/env python3
"""
Superset Dashboard Creation Script - Hardcoded Version
Directly inserts IAQ dashboard and chart configurations into Superset database
"""

import os
import sys
import uuid
# Note: sqlalchemy imports work inside Docker container
try:
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
except ImportError:
    print("Note: This script is designed to run inside Superset Docker container")

# Database configuration
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://postgres:changethis@db:5432/app')

def get_db_connection():
    """Get database connection"""
    try:
        engine = create_engine(DATABASE_URL)
        return engine.connect()
    except Exception as e:
        print(f"Database connection failed: {e}")
        sys.exit(1)

def insert_dashboard(conn):
    """Insert main IAQ dashboard"""
    
    # Dashboard data (hardcoded from existing dashboard)
    dashboard_data = {
        'dashboard_title': 'UNSW IAQ Monitoring Dashboard',
        'position_json': '''{"CHART-L0nRcC2bIJR":{"children":[],"id":"CHART-L0nRcC2bIJR","meta":{"chartId":1,"height":50,"sliceName":"Daily IAQ Trend CO₂","uuid":"8811129a-a80a-448b-940f-92ed782c09a3","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-NRzNXBVjdcl":{"children":[],"id":"CHART-NRzNXBVjdcl","meta":{"chartId":2,"height":50,"sliceName":"7-Day Temperature Forecast","uuid":"d5fc20b4-79db-4011-9b52-084a5b25f782","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-QkdzKsrBPa6":{"children":[],"id":"CHART-QkdzKsrBPa6","meta":{"chartId":3,"height":50,"sliceName":"Daily IAQ Trend Occupancy","uuid":"f2e8c5a1-234b-456c-789d-012345678901","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-T5mKdLpRxS8":{"children":[],"id":"CHART-T5mKdLpRxS8","meta":{"chartId":4,"height":50,"sliceName":"Daily IAQ Trend Humidity","uuid":"a1b2c3d4-e5f6-7890-1234-567890abcdef","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-W9nPrTvUyX2":{"children":[],"id":"CHART-W9nPrTvUyX2","meta":{"chartId":5,"height":50,"sliceName":"Daily IAQ Trend Temperature","uuid":"f6e5d4c3-b2a1-9087-6543-210987654321","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-Z3qLsXwByN7":{"children":[],"id":"CHART-Z3qLsXwByN7","meta":{"chartId":6,"height":50,"sliceName":"7-Day CO2 Forecast","uuid":"9876543210-abcd-ef12-3456-789012345678","width":6},"parents":["ROOT_ID"],"type":"CHART"},"CHART-M8kJgHfCvB4":{"children":[],"id":"CHART-M8kJgHfCvB4","meta":{"chartId":7,"height":50,"sliceName":"7-Day CO2 Humidity","uuid":"1357924680-qwer-tyui-opas-dfghjklzxcvb","width":6},"parents":["ROOT_ID"],"type":"CHART"},"ROOT_ID":{"children":["CHART-L0nRcC2bIJR","CHART-NRzNXBVjdcl","CHART-QkdzKsrBPa6","CHART-T5mKdLpRxS8","CHART-W9nPrTvUyX2","CHART-Z3qLsXwByN7","CHART-M8kJgHfCvB4"],"id":"ROOT_ID","type":"ROOT"}}''',
        'json_metadata': '''{"chart_configuration": {"1": {"id": 1, "crossFilters": {"scope": "global", "chartsInScope": [2, 3, 4, 5, 6, 7]}}, "2": {"id": 2, "crossFilters": {"scope": "global", "chartsInScope": [1, 3, 4, 5, 6, 7]}}, "3": {"id": 3, "crossFilters": {"scope": "global", "chartsInScope": [1, 2, 4, 5, 6, 7]}}, "4": {"id": 4, "crossFilters": {"scope": "global", "chartsInScope": [1, 2, 3, 5, 6, 7]}}, "5": {"id": 5, "crossFilters": {"scope": "global", "chartsInScope": [1, 2, 3, 4, 6, 7]}}, "6": {"id": 6, "crossFilters": {"scope": "global", "chartsInScope": [1, 2, 3, 4, 5, 7]}}, "7": {"id": 7, "crossFilters": {"scope": "global", "chartsInScope": [1, 2, 3, 4, 5, 6]}}}, "global_chart_configuration": {"scope": {"rootPath": ["ROOT_ID"], "excluded": []}, "chartsInScope": [1, 2, 3, 4, 5, 6, 7]}}''',
        'uuid': str(uuid.uuid4()),
        'published': True,
        'created_by_fk': 1,
        'changed_by_fk': 1
    }
    
    try:
        # Insert dashboard
        result = conn.execute(text("""
            INSERT INTO dashboards (dashboard_title, position_json, json_metadata, uuid, published, created_by_fk, changed_by_fk, created_on, changed_on)
            VALUES (:dashboard_title, :position_json, :json_metadata, :uuid, :published, :created_by_fk, :changed_by_fk, NOW(), NOW())
            RETURNING id
        """), dashboard_data)
        
        dashboard_id = result.fetchone()[0]
        print(f"Dashboard created with ID: {dashboard_id}")
        return dashboard_id
        
    except IntegrityError as e:
        if "duplicate key" in str(e):
            print("Dashboard already exists, skipping...")
            # Get existing dashboard ID
            result = conn.execute(text("SELECT id FROM dashboards WHERE dashboard_title = :title"), 
                                {'title': dashboard_data['dashboard_title']})
            return result.fetchone()[0]
        else:
            raise e

def insert_charts(conn):
    """Insert chart configurations"""
    
    # Chart configurations (hardcoded from existing charts)
    charts = [
        {
            'slice_name': 'Daily IAQ Trend CO₂',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 1,
            'datasource_type': 'table',
            'params': '''{"datasource":"1__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"value"},"label":"Average CO2"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"CO2"}],"color_scheme":"supersetColors","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': '8811129a-a80a-448b-940f-92ed782c09a3'
        },
        {
            'slice_name': '7-Day Temperature Forecast',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 2,
            'datasource_type': 'table',
            'params': '''{"datasource":"2__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"predicted_value"},"label":"Predicted Temperature"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"Temperature"}],"color_scheme":"bnbColors","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': 'd5fc20b4-79db-4011-9b52-084a5b25f782'
        },
        {
            'slice_name': 'Daily IAQ Trend Occupancy',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 1,
            'datasource_type': 'table',
            'params': '''{"datasource":"1__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"value"},"label":"Average Occupancy"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"Occupancy"}],"color_scheme":"googleCategory10c","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': 'f2e8c5a1-234b-456c-789d-012345678901'
        },
        {
            'slice_name': 'Daily IAQ Trend Humidity',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 1,
            'datasource_type': 'table',
            'params': '''{"datasource":"1__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"value"},"label":"Average Humidity"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"Humidity"}],"color_scheme":"d3Category10","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': 'a1b2c3d4-e5f6-7890-1234-567890abcdef'
        },
        {
            'slice_name': 'Daily IAQ Trend Temperature',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 1,
            'datasource_type': 'table',
            'params': '''{"datasource":"1__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"value"},"label":"Average Temperature"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"IN","comparator":["Temp1","Temp2"]}],"color_scheme":"lyftColors","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': 'f6e5d4c3-b2a1-9087-6543-210987654321'
        },
        {
            'slice_name': '7-Day CO2 Forecast',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 2,
            'datasource_type': 'table',
            'params': '''{"datasource":"2__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"predicted_value"},"label":"Predicted CO2"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"CO2"}],"color_scheme":"supersetColors","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': '9876543210-abcd-ef12-3456-789012345678'
        },
        {
            'slice_name': '7-Day Humidity Forecast',
            'viz_type': 'echarts_timeseries_smooth',
            'datasource_id': 2,
            'datasource_type': 'table',
            'params': '''{"datasource":"2__table","viz_type":"echarts_timeseries_smooth","x_axis":"timeslot","time_grain_sqla":"P1D","x_axis_sort_asc":true,"metrics":[{"aggregate":"AVG","column":{"column_name":"predicted_value"},"label":"Predicted Humidity"}],"adhoc_filters":[{"clause":"WHERE","subject":"metric","operator":"==","comparator":"Humidity"}],"color_scheme":"d3Category10","opacity":0.8,"markerEnabled":true,"markerSize":6,"minorSplitLine":false,"truncateYAxis":false,"y_axis_format":"SMART_NUMBER","logAxis":false,"y_axis_bounds":[null,null],"rich_tooltip":true,"tooltipTimeFormat":"smart_date","extra_form_data":{},"dashboards":[1]}''',
            'uuid': '1357924680-qwer-tyui-opas-dfghjklzxcvb'
        }
    ]
    
    chart_ids = []
    for chart in charts:
        try:
            # Insert chart
            chart_data = {
                **chart,
                'created_by_fk': 1,
                'changed_by_fk': 1,
                'perm': f'[PostgreSQL].[iaq_wide_v2](id:{chart["datasource_id"]})'
            }
            
            result = conn.execute(text("""
                INSERT INTO slices (slice_name, viz_type, datasource_id, datasource_type, params, uuid, created_by_fk, changed_by_fk, perm, created_on, changed_on)
                VALUES (:slice_name, :viz_type, :datasource_id, :datasource_type, :params, :uuid, :created_by_fk, :changed_by_fk, :perm, NOW(), NOW())
                RETURNING id
            """), chart_data)
            
            chart_id = result.fetchone()[0]
            chart_ids.append(chart_id)
            print(f"Chart '{chart['slice_name']}' created with ID: {chart_id}")
            
        except IntegrityError as e:
            if "duplicate key" in str(e):
                print(f"Chart '{chart['slice_name']}' already exists, skipping...")
                # Get existing chart ID
                result = conn.execute(text("SELECT id FROM slices WHERE slice_name = :name"), 
                                    {'name': chart['slice_name']})
                chart_ids.append(result.fetchone()[0])
            else:
                raise e
    
    return chart_ids

def link_dashboard_charts(conn, dashboard_id, chart_ids):
    """Link charts to dashboard"""
    
    for chart_id in chart_ids:
        try:
            conn.execute(text("""
                INSERT INTO dashboard_slices (dashboard_id, slice_id)
                VALUES (:dashboard_id, :slice_id)
            """), {'dashboard_id': dashboard_id, 'slice_id': chart_id})
            print(f"Linked chart {chart_id} to dashboard {dashboard_id}")
            
        except IntegrityError:
            print(f"Chart {chart_id} already linked to dashboard {dashboard_id}, skipping...")

def main():
    """Main execution function"""
    print("Creating Superset IAQ Dashboard...")
    
    conn = get_db_connection()
    
    try:
        # Insert dashboard
        dashboard_id = insert_dashboard(conn)
        
        # Insert charts
        chart_ids = insert_charts(conn)
        
        # Link charts to dashboard
        link_dashboard_charts(conn, dashboard_id, chart_ids)
        
        # Commit changes
        conn.commit()
        
        print("\nIAQ Dashboard created successfully!")
        print(f"Dashboard ID: {dashboard_id}")
        print(f"Chart IDs: {chart_ids}")
        print("\nAccess at: http://localhost:8088")
        print("Username: admin | Password: admin")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
        sys.exit(1)
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()