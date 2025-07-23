import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, LabelEncoder
import warnings
warnings.filterwarnings('ignore')

# 配置化参数
ROOM_SELECTION_CONFIG = {
    'min_completeness': 0.7,        # 最小完整度
    'min_data_points': 1000,        # 最小数据点数
    'max_rooms': None,              # 最大房间数（None=不限制）
    'min_rooms': 5,                 # 最小房间数
    'quality_weights': {            # 质量评分权重
        'completeness': 0.4,
        'continuity': 0.3,
        'data_density': 0.2,
        'temporal_coverage': 0.1
    },
    'fallback_strategy': 'lower_threshold',  # 降级策略
    'target_total_samples': 10000   # 目标总样本数
}

def calculate_data_continuity(room_data):
    """
    计算数据连续性评分
    """
    if len(room_data) < 2:
        return 0.0
    
    # 计算时间间隔
    time_diffs = room_data['hour'].diff().dropna()
    expected_interval = pd.Timedelta(hours=1)
    
    # 计算连续性：正常间隔的比例
    normal_intervals = (time_diffs == expected_interval).sum()
    total_intervals = len(time_diffs)
    
    if total_intervals == 0:
        return 0.0
    
    continuity_score = normal_intervals / total_intervals
    return continuity_score

def calculate_temporal_coverage(room_data, full_time_range):
    """
    计算时间覆盖度
    """
    if len(room_data) == 0:
        return 0.0
    
    # 计算实际覆盖的时间范围
    actual_start = room_data['hour'].min()
    actual_end = room_data['hour'].max()
    actual_range = (actual_end - actual_start).total_seconds() / 3600
    
    # 计算总时间范围
    total_range = (full_time_range.max() - full_time_range.min()).total_seconds() / 3600
    
    if total_range == 0:
        return 0.0
    
    coverage_score = actual_range / total_range
    return min(coverage_score, 1.0)

def calculate_data_density(room_data, metrics):
    """
    计算数据密度评分
    """
    if len(room_data) == 0:
        return 0.0
    
    # 计算各指标的非空数据密度
    densities = []
    for metric in metrics:
        if metric in room_data.columns:
            non_null_count = room_data[metric].notna().sum()
            density = non_null_count / len(room_data)
            densities.append(density)
    
    if len(densities) == 0:
        return 0.0
    
    # 返回平均密度
    return np.mean(densities)

def evaluate_room_quality(room_data, metrics, full_time_range, config):
    """
    多维度评估房间数据质量
    """
    # 1. 完整度评分
    complete_records = room_data[room_data[metrics].notna().all(axis=1)]
    completeness_score = len(complete_records) / len(room_data) if len(room_data) > 0 else 0.0
    
    # 2. 连续性评分
    continuity_score = calculate_data_continuity(room_data)
    
    # 3. 数据密度评分
    density_score = calculate_data_density(room_data, metrics)
    
    # 4. 时间覆盖度评分
    coverage_score = calculate_temporal_coverage(room_data, full_time_range)
    
    # 加权总分
    weights = config['quality_weights']
    total_score = (
        completeness_score * weights['completeness'] +
        continuity_score * weights['continuity'] +
        density_score * weights['data_density'] +
        coverage_score * weights['temporal_coverage']
    )
    
    return {
        'total_score': total_score,
        'completeness': completeness_score,
        'continuity': continuity_score,
        'data_density': density_score,
        'temporal_coverage': coverage_score,
        'complete_records': len(complete_records),
        'total_records': len(room_data)
    }

def log_room_selection_process(rooms_analysis, config):
    """
    详细记录房间选择过程
    """
    print(f"\n=== 房间选择过程分析 ===")
    print(f"候选房间总数: {len(rooms_analysis)}")
    
    print(f"\n各质量阈值的房间数:")
    for threshold in [0.5, 0.6, 0.7, 0.8, 0.9]:
        count = len(rooms_analysis[rooms_analysis['completeness'] > threshold])
        print(f"  完整度>{threshold:.0%}: {count}个房间")
    
    print(f"\n质量评分分布:")
    score_stats = rooms_analysis['total_score'].describe()
    print(f"  平均分: {score_stats['mean']:.3f}")
    print(f"  中位数: {score_stats['50%']:.3f}")
    print(f"  最高分: {score_stats['max']:.3f}")
    print(f"  最低分: {score_stats['min']:.3f}")
    
    print(f"\n当前筛选条件:")
    print(f"  最小完整度: {config['min_completeness']:.1%}")
    print(f"  最小数据点: {config['min_data_points']}")
    print(f"  最大房间数: {config['max_rooms'] or '无限制'}")

def smart_room_selection(df, metrics, config):
    """
    智能房间选择，支持降级策略
    """
    print(f"\n=== 智能房间选择开始 ===")
    original_config = config.copy()
    
    # 创建完整的时间范围用于覆盖度计算
    full_time_range = pd.date_range(
        start=df['hour'].min(), 
        end=df['hour'].max(), 
        freq='H'
    )
    
    # 分析所有房间
    rooms_analysis = []
    for room in df['SpaceIdentifier'].unique():
        room_data = df[df['SpaceIdentifier'] == room]
        
        if len(room_data) == 0:
            continue
            
        quality_info = evaluate_room_quality(room_data, metrics, full_time_range, config)
        quality_info['room'] = room
        rooms_analysis.append(quality_info)
    
    rooms_df = pd.DataFrame(rooms_analysis)
    
    if len(rooms_df) == 0:
        print("警告: 没有找到任何房间数据")
        return [], rooms_df
    
    # 记录选择过程
    log_room_selection_process(rooms_df, config)
    
    # 尝试标准条件选择
    attempt = 1
    while attempt <= 3:
        print(f"\n--- 尝试 {attempt}: 完整度阈值 {config['min_completeness']:.1%} ---")
        
        # 应用筛选条件
        filtered_rooms = rooms_df[
            (rooms_df['completeness'] >= config['min_completeness']) &
            (rooms_df['complete_records'] >= config['min_data_points'])
        ]
        
        # 按质量评分排序
        filtered_rooms = filtered_rooms.sort_values('total_score', ascending=False)
        
        # 应用数量限制
        if config['max_rooms'] is not None:
            filtered_rooms = filtered_rooms.head(config['max_rooms'])
        
        selected_rooms = filtered_rooms['room'].tolist()
        
        print(f"符合条件的房间数: {len(selected_rooms)}")
        
        # 检查是否满足最小房间数要求
        if len(selected_rooms) >= config['min_rooms']:
            print(f"✅ 选择成功: {len(selected_rooms)}个房间")
            break
        
        # 降级策略
        if config['fallback_strategy'] == 'lower_threshold' and attempt < 3:
            print(f"房间数不足({len(selected_rooms)} < {config['min_rooms']})，降低阈值...")
            config['min_completeness'] *= 0.85  # 降低15%
            config['min_data_points'] = int(config['min_data_points'] * 0.8)  # 降低20%
        
        attempt += 1
    
    # 验证数据量
    if selected_rooms:
        total_samples = filtered_rooms['complete_records'].sum()
        print(f"\n=== 数据量验证 ===")
        print(f"总样本数: {total_samples:,}")
        print(f"目标样本数: {config['target_total_samples']:,}")
        
        if total_samples < config['target_total_samples']:
            print(f"⚠️  数据量不足，建议考虑降低筛选条件或增加预测时间范围")
        else:
            print(f"✅ 数据量充足")
    
    # 显示最终选择的房间
    if selected_rooms:
        print(f"\n=== 最终选择的房间 ===")
        final_rooms = filtered_rooms[filtered_rooms['room'].isin(selected_rooms)]
        for i, (_, room_info) in enumerate(final_rooms.iterrows(), 1):
            print(f"{i}. {room_info['room']}:")
            print(f"   完整度: {room_info['completeness']:.1%}")
            print(f"   质量评分: {room_info['total_score']:.3f}")
            print(f"   完整记录: {room_info['complete_records']:,}")
            print(f"   连续性: {room_info['continuity']:.3f}")
    
    return selected_rooms, rooms_df

def prepare_tft_data_improved(input_file, output_file, target_variable='Temp', config=None):
    """
    改进的TFT数据预处理函数
    """
    
    if config is None:
        config = ROOM_SELECTION_CONFIG.copy()
    
    print("=== 改进的TFT数据预处理开始 ===")
    print(f"目标变量: {target_variable}")
    
    # 1. 读取数据
    print("\n1. 读取原始数据...")
    df = pd.read_csv(input_file, low_memory=False)
    df['Timeslot'] = pd.to_datetime(df['Timeslot'])
    
    print(f"   原始数据: {len(df):,} 行")
    print(f"   时间范围: {df['Timeslot'].min()} 到 {df['Timeslot'].max()}")
    
    # 清理数据，处理异常值
    print("   清理数据中的异常值...")
    metrics = ['CO2', 'Humidity', 'Occupancy', 'Temp']
    for col in metrics:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # 移除明显异常的值
    df.loc[df['CO2'] < 0, 'CO2'] = np.nan
    df.loc[df['CO2'] > 5000, 'CO2'] = np.nan
    df.loc[df['Humidity'] < 0, 'Humidity'] = np.nan
    df.loc[df['Humidity'] > 100, 'Humidity'] = np.nan
    df.loc[df['Occupancy'] < 0, 'Occupancy'] = np.nan
    df.loc[df['Temp'] < -10, 'Temp'] = np.nan
    df.loc[df['Temp'] > 50, 'Temp'] = np.nan
    
    # 2. 按小时聚合数据
    print("\n2. 按小时聚合数据...")
    df['hour'] = df['Timeslot'].dt.floor('H')
    
    agg_funcs = {
        'CO2': 'mean',
        'Humidity': 'mean', 
        'Occupancy': 'mean',
        'Temp': 'mean'
    }
    
    df_hourly = df.groupby(['SpaceIdentifier', 'hour']).agg(agg_funcs).reset_index()
    
    print(f"   聚合后数据: {len(df_hourly):,} 行")
    print(f"   时间点数: {df_hourly['hour'].nunique()} 小时")
    
    # 3. 智能房间选择
    print("\n3. 智能房间选择...")
    selected_rooms, rooms_analysis = smart_room_selection(df_hourly, metrics, config)
    
    if not selected_rooms:
        print("错误: 没有找到符合条件的房间")
        return None
    
    # 过滤数据
    df_filtered = df_hourly[df_hourly['SpaceIdentifier'].isin(selected_rooms)].copy()
    print(f"   过滤后数据: {len(df_filtered):,} 行")
    
    # 4. 创建完整的时间序列
    print("\n4. 创建完整的时间序列...")
    
    start_time = df_filtered['hour'].min()
    end_time = df_filtered['hour'].max()
    full_time_range = pd.date_range(start=start_time, end=end_time, freq='H')
    
    full_data = []
    for room in selected_rooms:
        room_template = pd.DataFrame({
            'SpaceIdentifier': room,
            'hour': full_time_range
        })
        full_data.append(room_template)
    
    df_full = pd.concat(full_data, ignore_index=True)
    df_complete = df_full.merge(df_filtered, on=['SpaceIdentifier', 'hour'], how='left')
    
    print(f"   完整时间序列: {len(df_complete):,} 行")
    
    # 5. 处理缺失值
    print("\n5. 处理缺失值...")
    
    def fill_missing_values(group):
        # 线性插值
        for col in ['CO2', 'Humidity', 'Temp']:
            if col in group.columns:
                group[col] = group[col].interpolate(method='linear')
        
        # 前向填充
        for col in ['Occupancy']:
            if col in group.columns:
                group[col] = group[col].fillna(method='ffill')
        
        # 后向填充剩余的缺失值
        for col in metrics:
            if col in group.columns:
                group[col] = group[col].fillna(method='bfill')
        
        return group
    
    df_complete = df_complete.groupby('SpaceIdentifier').apply(fill_missing_values).reset_index(drop=True)
    
    # 检查缺失值
    missing_counts = df_complete[metrics].isnull().sum()
    print(f"   缺失值处理后:")
    for col, count in missing_counts.items():
        print(f"   {col}: {count} 个缺失值")
    
    # 6. 添加时间特征
    print("\n6. 添加时间特征...")
    
    df_complete['hour_of_day'] = df_complete['hour'].dt.hour
    df_complete['day_of_week'] = df_complete['hour'].dt.dayofweek
    df_complete['month'] = df_complete['hour'].dt.month
    df_complete['is_weekend'] = (df_complete['day_of_week'] >= 5).astype(int)
    
    # 工作时间特征 (9-18点为工作时间)
    df_complete['is_business_hour'] = ((df_complete['hour_of_day'] >= 9) & 
                                      (df_complete['hour_of_day'] <= 18) & 
                                      (df_complete['is_weekend'] == 0)).astype(int)
    
    # 7. 创建TFT格式数据
    print("\n7. 创建TFT格式数据...")
    
    # 房间编码
    le_room = LabelEncoder()
    df_complete['entity_id'] = le_room.fit_transform(df_complete['SpaceIdentifier'])
    
    # 时间索引
    df_complete = df_complete.sort_values(['SpaceIdentifier', 'hour'])
    unique_times = sorted(df_complete['hour'].unique())
    time_mapping = {time: idx for idx, time in enumerate(unique_times)}
    df_complete['time_idx'] = df_complete['hour'].map(time_mapping)
    
    # 选择特征列
    feature_columns = [
        'entity_id',
        'time_idx',
        target_variable,
        'hour_of_day',
        'day_of_week',
        'month',
        'is_weekend',
        'is_business_hour',
    ]
    
    covariate_columns = [col for col in metrics if col != target_variable]
    feature_columns.extend(covariate_columns)
    
    tft_data = df_complete[feature_columns].copy()
    
    # 8. 数据标准化
    print("\n8. 数据标准化...")
    
    numeric_features = [target_variable] + covariate_columns
    scaler = StandardScaler()
    tft_data[numeric_features] = scaler.fit_transform(tft_data[numeric_features])
    
    # 9. 数据质量检查
    print("\n9. 数据质量检查...")
    
    print(f"   最终数据形状: {tft_data.shape}")
    print(f"   时间点数: {tft_data['time_idx'].nunique()}")
    print(f"   房间数: {tft_data['entity_id'].nunique()}")
    print(f"   总时间跨度: {len(unique_times)} 小时")
    
    # 检查每个房间的数据完整性
    for entity_id in tft_data['entity_id'].unique():
        entity_data = tft_data[tft_data['entity_id'] == entity_id]
        room_name = le_room.inverse_transform([entity_id])[0]
        print(f"   {room_name}: {len(entity_data)} 条记录")
    
    # 10. 保存数据
    print(f"\n10. 保存数据到 {output_file}...")
    tft_data.to_csv(output_file, index=False)
    
    # 保存房间编码映射
    room_mapping = pd.DataFrame({
        'room_name': le_room.classes_,
        'entity_id': range(len(le_room.classes_))
    })
    room_mapping.to_csv(output_file.replace('.csv', '_room_mapping.csv'), index=False)
    
    # 保存时间映射
    time_mapping_df = pd.DataFrame({
        'datetime': unique_times,
        'time_idx': range(len(unique_times))
    })
    time_mapping_df.to_csv(output_file.replace('.csv', '_time_mapping.csv'), index=False)
    
    # 保存房间分析结果
    rooms_analysis.to_csv(output_file.replace('.csv', '_rooms_analysis.csv'), index=False)
    
    print(f"\n=== 改进的数据预处理完成 ===")
    print(f"主要输出文件: {output_file}")
    print(f"房间映射文件: {output_file.replace('.csv', '_room_mapping.csv')}")
    print(f"时间映射文件: {output_file.replace('.csv', '_time_mapping.csv')}")
    print(f"房间分析文件: {output_file.replace('.csv', '_rooms_analysis.csv')}")
    
    return tft_data

def create_train_val_test_split(tft_data, output_prefix, train_ratio=0.7, val_ratio=0.15):
    """
    创建训练、验证、测试数据集
    """
    print(f"\n=== 创建数据集分割 ===")
    
    # 按时间顺序分割
    unique_times = sorted(tft_data['time_idx'].unique())
    n_times = len(unique_times)
    
    train_end = int(n_times * train_ratio)
    val_end = int(n_times * (train_ratio + val_ratio))
    
    train_times = unique_times[:train_end]
    val_times = unique_times[train_end:val_end]
    test_times = unique_times[val_end:]
    
    train_data = tft_data[tft_data['time_idx'].isin(train_times)]
    val_data = tft_data[tft_data['time_idx'].isin(val_times)]
    test_data = tft_data[tft_data['time_idx'].isin(test_times)]
    
    print(f"训练集: {len(train_data)} 条记录 ({len(train_times)} 个时间点)")
    print(f"验证集: {len(val_data)} 条记录 ({len(val_times)} 个时间点)")
    print(f"测试集: {len(test_data)} 条记录 ({len(test_times)} 个时间点)")
    
    # 保存分割后的数据
    train_data.to_csv(f"{output_prefix}_train.csv", index=False)
    val_data.to_csv(f"{output_prefix}_val.csv", index=False)
    test_data.to_csv(f"{output_prefix}_test.csv", index=False)
    
    print(f"训练数据: {output_prefix}_train.csv")
    print(f"验证数据: {output_prefix}_val.csv")
    print(f"测试数据: {output_prefix}_test.csv")

if __name__ == '__main__':
    # 使用改进的房间选择策略处理温度数据
    print("=== 使用改进的房间选择策略 ===")
    
    # 自定义配置
    custom_config = ROOM_SELECTION_CONFIG.copy()
    custom_config['min_completeness'] = 0.7
    custom_config['min_data_points'] = 1000
    custom_config['max_rooms'] = None  # 不限制房间数
    custom_config['min_rooms'] = 3
    
    output_file = 'tft_data_temp_improved.csv'
    
    # 准备数据
    tft_data = prepare_tft_data_improved(
        input_file='C27_2025_IAQ_data_wide_merged.csv',
        output_file=output_file,
        target_variable='Temp',
        config=custom_config
    )
    
    if tft_data is not None:
        # 创建数据集分割
        create_train_val_test_split(
            tft_data=tft_data,
            output_prefix='tft_data_temp_improved'
        )
        
        print("\n=== 处理完成 ===")
        print("改进的房间选择策略已应用，数据处理完成！")
    else:
        print("数据处理失败！")