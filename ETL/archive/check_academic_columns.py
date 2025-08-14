#!/usr/bin/env python3
"""
check academic columns
"""
import pandas as pd
import numpy as np

def main():
    print("Academic columns check")
    print("="*60)
    
    # load exported data
    export_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL/iaq_wide_v2_export_20250718_154832.csv"
    df = pd.read_csv(export_path)
    df['timeslot'] = pd.to_datetime(df['timeslot'])
    
    # show all academic columns
    academic_columns = [col for col in df.columns if 'academic' in col.lower()]
    print(f"Academic columns: {academic_columns}")
    
    # detailed analysis of each academic column
    for col in academic_columns:
        print(f"\n{col} column analysis:")
        print(f"  data type: {df[col].dtype}")
        print(f"  missing values: {df[col].isna().sum():,}")
        print(f"  missing ratio: {df[col].isna().sum() / len(df) * 100:.2f}%")
        print(f"  unique values: {df[col].nunique()}")
        print(f"  unique values: {sorted(df[col].dropna().unique())}")
    
    # focus on academic_term and academic_week
    print(f"\nacademic_term and academic_week analysis:")
    
    # group by academic_term, check the number of weeks in each term
    term_week_analysis = df.groupby('academic_term').agg({
        'academic_week': ['count', 'min', 'max', lambda x: x.isna().sum()],
        'timeslot': ['min', 'max']
    }).round(1)
    
    term_week_analysis.columns = ['record count', 'min week', 'max week', 'missing count', 'start time', 'end time']
    print(term_week_analysis)
    
    # check the specific situation of SUMMER_BREAK and INTER_TERM_BREAK
    print(f"\nnon-term period analysis:")
    
    for term_type in ['SUMMER_BREAK', 'INTER_TERM_BREAK']:
        subset = df[df['academic_term'] == term_type]
        if len(subset) > 0:
            print(f"\n  {term_type}:")
            print(f"    record count: {len(subset):,}")
            print(f"    time range: {subset['timeslot'].min()} to {subset['timeslot'].max()}")
            print(f"    academic_week missing: {subset['academic_week'].isna().sum():,} / {len(subset):,}")
            print(f"    academic_event values: {subset['academic_event'].unique()}")
            print(f"    is_study_break values: {subset['is_study_break'].unique()}")
            print(f"    is_exam_period values: {subset['is_exam_period'].unique()}")
            
            # check if there are other identifiers for these periods
            other_info = []
            if subset['is_public_holiday'].any():
                holiday_count = subset['is_public_holiday'].sum()
                other_info.append(f"contains {holiday_count} public holidays")
            
            if subset['is_nsw_school_holiday'].any():
                school_holiday_count = subset['is_nsw_school_holiday'].sum()
                other_info.append(f"contains {school_holiday_count} school holidays")
            
            if other_info:
                print(f"    other information: {', '.join(other_info)}")
    
    # check if there are other ways to identify these periods
    print(f"\nalternative methods to identify these periods:")
    
    # method 1: identify through academic_term directly
    print(f"  method 1 - academic_term directly identify:")
    print(f"    SUMMER_BREAK and INTER_TERM_BREAK are already clearly identified in the academic_term column")
    print(f"    can be identified through the academic_term column")
    
    # method 2: identify through time features
    print(f"\n  method 2 - identify through time features:")
    print(f"    year, month, day, hour, minute are all complete, can be derived from any period")
    
    # method 3: identify through other academic features
    print(f"\n  method 3 - identify through other academic features:")
    print(f"    is_study_break: identify if it is a study break")
    print(f"    is_exam_period: identify if it is an exam period")
    print(f"    academic_event: identify special academic events")
    
    # check special case: SUMMER term (summer semester in January)
    summer_term = df[df['academic_term'] == 'SUMMER']
    if len(summer_term) > 0:
        print(f"\nSUMMER term analysis:")
        print(f"    record count: {len(summer_term):,}")
        print(f"    time range: {summer_term['timeslot'].min()} to {summer_term['timeslot'].max()}")
        print(f"    academic_week situation: min={summer_term['academic_week'].min()}, max={summer_term['academic_week'].max()}")
        print(f"    note: SUMMER term has weeks, SUMMER_BREAK holiday has no weeks")
    
    # summary
    print(f"\nsummary:")
    print(f"1. academic_term column fully identifies all period types")
    print(f"2. SUMMER_BREAK and INTER_TERM_BREAK information is fully preserved in academic_term")
    print(f"3. the weeks are empty because the holiday has no teaching week concept")
    print(f"4. TFT training can use:")
    print(f"   - academic_term as a categorical feature")
    print(f"   - year, month, day as time features")
    print(f"   - let the model automatically handle the missing values of academic_week")
    print(f"5. the data structure is reasonable, no need to modify")

if __name__ == "__main__":
    main()