#!/usr/bin/env python3
"""
详细对比最优数据集与导出宽表的数据匹配情况
"""
import pandas as pd
import numpy as np

def main():
    print("🔍 详细数据匹配分析")
    print("="*60)
    
    # 加载数据
    optimal_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    export_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL/iaq_wide_v2_export_20250718_154832.csv"
    
    print("正在加载数据...")
    optimal_df = pd.read_csv(optimal_path)
    export_df = pd.read_csv(export_path)
    
    # 显示最优数据集的基本信息
    print(f"\n最优数据集 (C27_optimal_9rooms_84days_30min.csv):")
    print(f"- 总行数: {len(optimal_df):,}")
    print(f"- 列: {list(optimal_df.columns)}")
    print(f"- 时间范围: {optimal_df['Timeslot'].min()} 到 {optimal_df['Timeslot'].max()}")
    print(f"- 房间数: {optimal_df['SpaceIdentifier'].nunique()}")
    print(f"- 房间列表: {sorted(optimal_df['SpaceIdentifier'].unique())}")
    print(f"- 指标类型: {sorted(optimal_df['Metric'].unique())}")
    
    # 转换最优数据集为宽表格式进行对比
    print(f"\n🔄 将最优数据集转换为宽表格式...")
    optimal_wide = optimal_df.pivot_table(
        index=['Timeslot', 'SpaceIdentifier', 'Level', 'BuildingIdentifier'],
        columns='Metric',
        values='Value',
        aggfunc='first'
    ).reset_index()
    
    # 重命名列以匹配导出数据格式
    optimal_wide.columns.name = None
    optimal_wide = optimal_wide.rename(columns={
        'Timeslot': 'timeslot',
        'SpaceIdentifier': 'space_identifier',
        'Level': 'level',
        'BuildingIdentifier': 'building_identifier'
    })
    
    print(f"转换后宽表行数: {len(optimal_wide):,}")
    print(f"转换后列: {list(optimal_wide.columns)}")
    
    # 标准化时间格式
    optimal_wide['timeslot'] = pd.to_datetime(optimal_wide['timeslot'])
    export_df['timeslot'] = pd.to_datetime(export_df['timeslot'])
    
    # 创建匹配键
    optimal_wide['match_key'] = (
        optimal_wide['timeslot'].dt.strftime('%Y-%m-%d %H:%M:%S') + "_" + 
        optimal_wide['space_identifier'].astype(str)
    )
    export_df['match_key'] = (
        export_df['timeslot'].dt.strftime('%Y-%m-%d %H:%M:%S') + "_" + 
        export_df['space_identifier'].astype(str)
    )
    
    # 分析匹配情况
    optimal_keys = set(optimal_wide['match_key'])
    export_keys = set(export_df['match_key'])
    
    matched_keys = optimal_keys.intersection(export_keys)
    missing_from_export = optimal_keys - export_keys
    extra_in_export = export_keys - optimal_keys
    
    print(f"\n📊 数据匹配统计:")
    print(f"- 最优数据集记录数: {len(optimal_keys):,}")
    print(f"- 导出宽表记录数: {len(export_keys):,}")
    print(f"- 完全匹配记录数: {len(matched_keys):,}")
    print(f"- 覆盖率: {len(matched_keys)/len(optimal_keys)*100:.2f}%")
    
    if missing_from_export:
        print(f"\n❌ 导出数据中缺失的记录:")
        print(f"   缺失数量: {len(missing_from_export):,}")
        
        # 分析缺失的原因
        missing_samples = list(missing_from_export)[:10]
        print(f"   缺失样例: {missing_samples}")
        
        # 分析缺失的时间模式
        missing_times = []
        missing_rooms = []
        for key in missing_samples:
            time_str, room = key.split("_", 1)
            missing_times.append(time_str)
            missing_rooms.append(room)
        
        print(f"   缺失时间样例: {missing_times[:5]}")
        print(f"   缺失房间样例: {missing_rooms[:5]}")
        
    else:
        print(f"\n✅ 完美匹配: 所有最优数据集的记录都在导出数据中找到！")
    
    if extra_in_export:
        print(f"\n➕ 导出数据中的额外记录:")
        print(f"   额外数量: {len(extra_in_export):,}")
        extra_samples = list(extra_in_export)[:10]
        print(f"   额外样例: {extra_samples}")
        
        # 分析额外数据的时间范围
        extra_times = []
        for key in extra_samples:
            time_str, room = key.split("_", 1)
            extra_times.append(time_str)
        print(f"   额外时间样例: {extra_times[:5]}")
    
    # 分析指标值的匹配情况
    if matched_keys:
        print(f"\n🔍 指标值匹配度分析:")
        
        # 选择一些匹配的记录进行值对比
        sample_keys = list(matched_keys)[:100]  # 取前100个样本
        
        metrics_to_check = ['co2', 'humidity', 'temperature']
        
        for metric in metrics_to_check:
            if metric in optimal_wide.columns and metric in export_df.columns:
                # 获取样本数据
                opt_sample = optimal_wide[optimal_wide['match_key'].isin(sample_keys)].set_index('match_key')[metric]
                exp_sample = export_df[export_df['match_key'].isin(sample_keys)].set_index('match_key')[metric]
                
                # 确保索引对齐
                common_keys = opt_sample.index.intersection(exp_sample.index)
                opt_values = opt_sample.loc[common_keys]
                exp_values = exp_sample.loc[common_keys]
                
                # 计算差异
                differences = np.abs(opt_values - exp_values)
                max_diff = differences.max()
                mean_diff = differences.mean()
                
                print(f"   {metric}:")
                print(f"     最大差异: {max_diff:.3f}")
                print(f"     平均差异: {mean_diff:.3f}")
                
                if mean_diff < 0.01:
                    print(f"     ✅ 数值匹配度: 优秀")
                elif mean_diff < 0.1:
                    print(f"     ✅ 数值匹配度: 良好")
                else:
                    print(f"     ⚠️  数值匹配度: 需检查")
    
    # 总结评估
    print(f"\n🎯 最终评估:")
    coverage_rate = len(matched_keys)/len(optimal_keys)*100 if optimal_keys else 0
    
    if coverage_rate >= 99:
        print(f"✅ 数据完整性: {coverage_rate:.1f}% - 完美")
    elif coverage_rate >= 95:
        print(f"✅ 数据完整性: {coverage_rate:.1f}% - 优秀")
    elif coverage_rate >= 90:
        print(f"⚠️  数据完整性: {coverage_rate:.1f}% - 良好")
    else:
        print(f"❌ 数据完整性: {coverage_rate:.1f}% - 需要改进")
    
    # 额外特征价值评估
    extra_features = len(export_df.columns) - 6  # 减去基础的6列
    print(f"✅ 额外特征数量: {extra_features}")
    
    if coverage_rate >= 95 and extra_features >= 20:
        print(f"\n🎉 结论: 导出的宽表数据完全可以用于TFT训练！")
        print(f"    - 包含了最优数据集的所有关键数据")
        print(f"    - 提供了丰富的额外特征")
        print(f"    - 数据质量优秀")
    elif coverage_rate >= 90:
        print(f"\n✅ 结论: 导出的宽表数据适合用于TFT训练")
    else:
        print(f"\n⚠️  结论: 建议先补齐缺失数据再进行训练")

if __name__ == "__main__":
    main()