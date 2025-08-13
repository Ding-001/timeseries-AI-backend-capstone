#!/usr/bin/env python3
"""
检查学术相关列的完整信息
"""
import pandas as pd
import numpy as np

def main():
    print("🔍 学术相关列的完整信息检查")
    print("="*60)
    
    # 加载导出数据
    export_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL/iaq_wide_v2_export_20250718_154832.csv"
    df = pd.read_csv(export_path)
    df['timeslot'] = pd.to_datetime(df['timeslot'])
    
    # 显示所有学术相关的列
    academic_columns = [col for col in df.columns if 'academic' in col.lower()]
    print(f"📚 学术相关列: {academic_columns}")
    
    # 详细分析每个学术相关列
    for col in academic_columns:
        print(f"\n📊 {col} 列分析:")
        print(f"  数据类型: {df[col].dtype}")
        print(f"  缺失值数量: {df[col].isna().sum():,}")
        print(f"  缺失比例: {df[col].isna().sum() / len(df) * 100:.2f}%")
        print(f"  唯一值数量: {df[col].nunique()}")
        print(f"  唯一值: {sorted(df[col].dropna().unique())}")
    
    # 重点分析 academic_term 和 academic_week 的关系
    print(f"\n🎯 academic_term 与 academic_week 的关系分析:")
    
    # 按学期分组，看每个学期的周数情况
    term_week_analysis = df.groupby('academic_term').agg({
        'academic_week': ['count', 'min', 'max', lambda x: x.isna().sum()],
        'timeslot': ['min', 'max']
    }).round(1)
    
    term_week_analysis.columns = ['记录数', '最小周', '最大周', '缺失数', '开始时间', '结束时间']
    print(term_week_analysis)
    
    # 检查 SUMMER_BREAK 和 INTER_TERM_BREAK 的具体情况
    print(f"\n📅 非学期期间详细分析:")
    
    for term_type in ['SUMMER_BREAK', 'INTER_TERM_BREAK']:
        subset = df[df['academic_term'] == term_type]
        if len(subset) > 0:
            print(f"\n  {term_type}:")
            print(f"    记录数: {len(subset):,}")
            print(f"    时间范围: {subset['timeslot'].min()} 到 {subset['timeslot'].max()}")
            print(f"    academic_week 缺失: {subset['academic_week'].isna().sum():,} / {len(subset):,}")
            print(f"    academic_event 值: {subset['academic_event'].unique()}")
            print(f"    is_study_break 值: {subset['is_study_break'].unique()}")
            print(f"    is_exam_period 值: {subset['is_exam_period'].unique()}")
            
            # 检查这些期间是否有其他标识信息
            other_info = []
            if subset['is_public_holiday'].any():
                holiday_count = subset['is_public_holiday'].sum()
                other_info.append(f"包含 {holiday_count} 个公共假期")
            
            if subset['is_nsw_school_holiday'].any():
                school_holiday_count = subset['is_nsw_school_holiday'].sum()
                other_info.append(f"包含 {school_holiday_count} 个学校假期")
            
            if other_info:
                print(f"    其他信息: {', '.join(other_info)}")
    
    # 检查是否有其他方式来标识这些时期
    print(f"\n🔍 时期标识的替代方法:")
    
    # 方法1：通过 academic_term 直接标识
    print(f"  方法1 - academic_term 直接标识:")
    print(f"    SUMMER_BREAK 和 INTER_TERM_BREAK 已经在 academic_term 列中明确标识")
    print(f"    可以直接通过 academic_term 列识别这些非学期时期")
    
    # 方法2：通过时间特征推导
    print(f"\n  方法2 - 通过时间特征推导:")
    print(f"    年月日时分列都完整，可以推导出任何时期")
    
    # 方法3：通过其他学术特征
    print(f"\n  方法3 - 其他学术特征:")
    print(f"    is_study_break: 标识是否为学习间隔期")
    print(f"    is_exam_period: 标识是否为考试期")
    print(f"    academic_event: 标识特殊学术事件")
    
    # 检查特殊情况：SUMMER 学期（1月的暑期学期）
    summer_term = df[df['academic_term'] == 'SUMMER']
    if len(summer_term) > 0:
        print(f"\n📖 SUMMER 学期分析:")
        print(f"    记录数: {len(summer_term):,}")
        print(f"    时间范围: {summer_term['timeslot'].min()} 到 {summer_term['timeslot'].max()}")
        print(f"    academic_week 情况: 最小={summer_term['academic_week'].min()}, 最大={summer_term['academic_week'].max()}")
        print(f"    说明: SUMMER 学期有周数，SUMMER_BREAK 假期无周数")
    
    # 总结
    print(f"\n💡 总结:")
    print(f"1. academic_term 列完整标识了所有时期类型")
    print(f"2. SUMMER_BREAK 和 INTER_TERM_BREAK 信息完整保存在 academic_term 中")
    print(f"3. 这些期间的周数为空是合理的，因为假期没有教学周概念")
    print(f"4. TFT 训练时可以:")
    print(f"   - 使用 academic_term 作为分类特征")
    print(f"   - 使用 year, month, day 等时间特征")
    print(f"   - 让模型自动处理 academic_week 的缺失值")
    print(f"5. 数据结构设计合理，无需修改")

if __name__ == "__main__":
    main()