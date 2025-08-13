import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, LabelEncoder
import warnings
warnings.filterwarnings('ignore')

# configuration parameters
ROOM_SELECTION_CONFIG = {
    'min_completeness': 0.7,        # minimum completeness
    'min_data_points': 1000,        # minimum data points
    'max_rooms': None,              # maximum rooms (None=no limit)
    'min_rooms': 5,                 # minimum rooms
    'quality_weights': {            # quality score weights
        'completeness': 0.4,
        'continuity': 0.3,
        'data_density': 0.2,
        'temporal_coverage': 0.1
    },
    'fallback_strategy': 'lower_threshold',  # fallback strategy
    'target_total_samples': 10000   # target total samples
}


def calculate_data_continuity(room_data):
    """
    calculate data continuity score
    """
    if len(room_data) < 2:
        return 0.0

    # calculate time interval
    time_diffs = room_data['hour'].diff().dropna()
    expected_interval = pd.Timedelta(hours=1)

    # calculate continuity: proportion of normal intervals
    normal_intervals = (time_diffs == expected_interval).sum()
    total_intervals = len(time_diffs)

    if total_intervals == 0:
        return 0.0

    continuity_score = normal_intervals / total_intervals
    return continuity_score


def calculate_temporal_coverage(room_data, full_time_range):
    """
    calculate temporal coverage
    """
    if len(room_data) == 0:
        return 0.0

    # calculate actual covered time range
    actual_start = room_data['hour'].min()
    actual_end = room_data['hour'].max()
    actual_range = (actual_end - actual_start).total_seconds() / 3600

    # calculate total time range
    total_range = (full_time_range.max() -
                   full_time_range.min()).total_seconds() / 3600

    if total_range == 0:
        return 0.0

    coverage_score = actual_range / total_range
    return min(coverage_score, 1.0)


def calculate_data_density(room_data, metrics):
    """
    calculate data density score
    """
    if len(room_data) == 0:
        return 0.0

    # calculate non-null data density for each metric
    densities = []
    for metric in metrics:
        if metric in room_data.columns:
            non_null_count = room_data[metric].notna().sum()
            density = non_null_count / len(room_data)
            densities.append(density)

    if len(densities) == 0:
        return 0.0

    # return average density
    return np.mean(densities)


def evaluate_room_quality(room_data, metrics, full_time_range, config):
    """
    multi-dimensional evaluation of room data quality
    """
    # 1. completeness score
    complete_records = room_data[room_data[metrics].notna().all(axis=1)]
    completeness_score = len(complete_records) / \
        len(room_data) if len(room_data) > 0 else 0.0

    # 2. continuity score
    continuity_score = calculate_data_continuity(room_data)

    # 3. data density score
    density_score = calculate_data_density(room_data, metrics)

    # 4. temporal coverage score
    coverage_score = calculate_temporal_coverage(room_data, full_time_range)

    # weighted total score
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
    detailed record of room selection process
    """
    print(f"\n=== room selection process analysis ===")
    print(f"candidate room total: {len(rooms_analysis)}")

    print(f"\nroom number for each quality threshold:")
    for threshold in [0.5, 0.6, 0.7, 0.8, 0.9]:
        count = len(rooms_analysis[rooms_analysis['completeness'] > threshold])
        print(f"  completeness>{threshold:.0%}: {count} rooms")

    print(f"\nquality score distribution:")
    score_stats = rooms_analysis['total_score'].describe()
    print(f"average score: {score_stats['mean']:.3f}")
    print(f"median score: {score_stats['50%']:.3f}")
    print(f"highest score: {score_stats['max']:.3f}")
    print(f"lowest score: {score_stats['min']:.3f}")

    print(f"\ncurrent screening conditions:")
    print(f"minimum completeness: {config['min_completeness']:.1%}")
    print(f"minimum data points: {config['min_data_points']}")
    print(f"maximum rooms: {config['max_rooms'] or 'no limit'}")


def smart_room_selection(df, metrics, config):
    """
    smart room selection, support fallback strategy
    """
    print(f"\n=== smart room selection starts ===")
    original_config = config.copy()

    # create full time range for coverage calculation
    full_time_range = pd.date_range(
        start=df['hour'].min(),
        end=df['hour'].max(),
        freq='H'
    )

    # analyze all rooms
    rooms_analysis = []
    for room in df['SpaceIdentifier'].unique():
        room_data = df[df['SpaceIdentifier'] == room]

        if len(room_data) == 0:
            continue

        quality_info = evaluate_room_quality(
            room_data, metrics, full_time_range, config)
        quality_info['room'] = room
        rooms_analysis.append(quality_info)

    rooms_df = pd.DataFrame(rooms_analysis)

    if len(rooms_df) == 0:
        print("warning: no room data found")
        return [], rooms_df

    # record selection process
    log_room_selection_process(rooms_df, config)

    # try standard condition selection
    attempt = 1
    while attempt <= 3:
        print(
            f"\n--- try {attempt}: completeness threshold {config['min_completeness']:.1%} ---")

        # apply screening conditions
        filtered_rooms = rooms_df[
            (rooms_df['completeness'] >= config['min_completeness']) &
            (rooms_df['complete_records'] >= config['min_data_points'])
        ]

        # sort by quality score
        filtered_rooms = filtered_rooms.sort_values(
            'total_score', ascending=False)

        # apply quantity limit
        if config['max_rooms'] is not None:
            filtered_rooms = filtered_rooms.head(config['max_rooms'])

        selected_rooms = filtered_rooms['room'].tolist()

        print(f"number of rooms meeting conditions: {len(selected_rooms)}")

        # check if minimum room number requirement is met
        if len(selected_rooms) >= config['min_rooms']:
            print(f"selection successful: {len(selected_rooms)} rooms")
            break

        # fallback strategy
        if config['fallback_strategy'] == 'lower_threshold' and attempt < 3:
            print(
                f"room number insufficient ({len(selected_rooms)} < {config['min_rooms']}), lower threshold...")
            config['min_completeness'] *= 0.85  # decrease by 15%
            config['min_data_points'] = int(
                config['min_data_points'] * 0.8)  # decrease by 20%

        attempt += 1

    # verify data quantity
    if selected_rooms:
        total_samples = filtered_rooms['complete_records'].sum()
        print(f"\n=== data quantity verification ===")
        print(f"total samples: {total_samples:,}")
        print(f"target samples: {config['target_total_samples']:,}")

        if total_samples < config['target_total_samples']:
            print(f"data quantity insufficient, consider lowering screening conditions or increasing prediction time range")
        else:
            print(f"data quantity sufficient")

    # display final selected rooms
    if selected_rooms:
        print(f"\n=== final selected rooms ===")
        final_rooms = filtered_rooms[filtered_rooms['room'].isin(
            selected_rooms)]
        for i, (_, room_info) in enumerate(final_rooms.iterrows(), 1):
            print(f"{i}. {room_info['room']}:")
            print(f"completeness: {room_info['completeness']:.1%}")
            print(f"quality score: {room_info['total_score']:.3f}")
            print(f"complete records: {room_info['complete_records']:,}")
            print(f"continuity: {room_info['continuity']:.3f}")

    return selected_rooms, rooms_df


def prepare_tft_data_improved(input_file, output_file, target_variable='Temp', config=None):
    """
    improved TFT data preprocessing function
    """

    if config is None:
        config = ROOM_SELECTION_CONFIG.copy()

    print("=== improved TFT data preprocessing starts ===")
    print(f"target variable: {target_variable}")

    # 1. read data
    print("\n1. read original data...")
    df = pd.read_csv(input_file, low_memory=False)
    df['Timeslot'] = pd.to_datetime(df['Timeslot'])

    print(f"original data: {len(df):,} rows")
    print(f"time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")

    # clean data, handle outliers
    print("\nclean data, handle outliers...")
    metrics = ['CO2', 'Humidity', 'Occupancy', 'Temp']
    for col in metrics:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # remove obviously abnormal values
    df.loc[df['CO2'] < 0, 'CO2'] = np.nan
    df.loc[df['CO2'] > 5000, 'CO2'] = np.nan
    df.loc[df['Humidity'] < 0, 'Humidity'] = np.nan
    df.loc[df['Humidity'] > 100, 'Humidity'] = np.nan
    df.loc[df['Occupancy'] < 0, 'Occupancy'] = np.nan
    df.loc[df['Temp'] < -10, 'Temp'] = np.nan
    df.loc[df['Temp'] > 50, 'Temp'] = np.nan

    # 2. aggregate data by hour
    print("\n2. aggregate data by hour...")
    df['hour'] = df['Timeslot'].dt.floor('H')

    agg_funcs = {
        'CO2': 'mean',
        'Humidity': 'mean',
        'Occupancy': 'mean',
        'Temp': 'mean'
    }

    df_hourly = df.groupby(['SpaceIdentifier', 'hour']
                           ).agg(agg_funcs).reset_index()

    print(f"aggregated data: {len(df_hourly):,} rows")
    print(f"time points: {df_hourly['hour'].nunique()} hours")

    # 3. smart room selection
    print("\n3. smart room selection...")
    selected_rooms, rooms_analysis = smart_room_selection(
        df_hourly, metrics, config)

    if not selected_rooms:
        print("error: no room found")
        return None

    # filter data
    df_filtered = df_hourly[df_hourly['SpaceIdentifier'].isin(
        selected_rooms)].copy()
    print(f"filtered data: {len(df_filtered):,} rows")

    # 4. create full time series
    print("\n4. create full time series...")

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
    df_complete = df_full.merge(
        df_filtered, on=['SpaceIdentifier', 'hour'], how='left')

    print(f"full time series: {len(df_complete):,} rows")

    # 5. handle missing values
    print("\n5. handle missing values...")

    def fill_missing_values(group):
        # linear interpolation
        for col in ['CO2', 'Humidity', 'Temp']:
            if col in group.columns:
                group[col] = group[col].interpolate(method='linear')

        # forward fill
        for col in ['Occupancy']:
            if col in group.columns:
                group[col] = group[col].fillna(method='ffill')

        # backward fill remaining missing values
        for col in metrics:
            if col in group.columns:
                group[col] = group[col].fillna(method='bfill')

        return group

    df_complete = df_complete.groupby('SpaceIdentifier').apply(
        fill_missing_values).reset_index(drop=True)

    # check missing values
    missing_counts = df_complete[metrics].isnull().sum()
    print(f"missing values after handling:")
    for col, count in missing_counts.items():
        print(f"{col}: {count} missing values")

    # 6. add time features
    print("\n6. add time features...")

    df_complete['hour_of_day'] = df_complete['hour'].dt.hour
    df_complete['day_of_week'] = df_complete['hour'].dt.dayofweek
    df_complete['month'] = df_complete['hour'].dt.month
    df_complete['is_weekend'] = (df_complete['day_of_week'] >= 5).astype(int)

    # business hour features (9-18 is business hour)
    df_complete['is_business_hour'] = ((df_complete['hour_of_day'] >= 9) &
                                       (df_complete['hour_of_day'] <= 18) &
                                       (df_complete['is_weekend'] == 0)).astype(int)

    # 7. create TFT format data
    print("\n7. create TFT format data...")

    # room encoding
    le_room = LabelEncoder()
    df_complete['entity_id'] = le_room.fit_transform(
        df_complete['SpaceIdentifier'])

    # time index
    df_complete = df_complete.sort_values(['SpaceIdentifier', 'hour'])
    unique_times = sorted(df_complete['hour'].unique())
    time_mapping = {time: idx for idx, time in enumerate(unique_times)}
    df_complete['time_idx'] = df_complete['hour'].map(time_mapping)

    # select feature columns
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

    # data standardization
    print("\n8. data standardization...")

    numeric_features = [target_variable] + covariate_columns
    scaler = StandardScaler()
    tft_data[numeric_features] = scaler.fit_transform(
        tft_data[numeric_features])

    # data quality check
    print("\n9. data quality check...")

    print(f"final data shape: {tft_data.shape}")
    print(f"time points: {tft_data['time_idx'].nunique()}")
    print(f"rooms: {tft_data['entity_id'].nunique()}")
    print(f"total time span: {len(unique_times)} hours")

    # check data completeness for each room
    for entity_id in tft_data['entity_id'].unique():
        entity_data = tft_data[tft_data['entity_id'] == entity_id]
        room_name = le_room.inverse_transform([entity_id])[0]
        print(f"{room_name}: {len(entity_data)} records")

    # 10. save data
    print(f"\n10. save data to {output_file}...")
    tft_data.to_csv(output_file, index=False)

    # save room encoding mapping
    room_mapping = pd.DataFrame({
        'room_name': le_room.classes_,
        'entity_id': range(len(le_room.classes_))
    })
    room_mapping.to_csv(output_file.replace(
        '.csv', '_room_mapping.csv'), index=False)

    # save time mapping
    time_mapping_df = pd.DataFrame({
        'datetime': unique_times,
        'time_idx': range(len(unique_times))
    })
    time_mapping_df.to_csv(output_file.replace(
        '.csv', '_time_mapping.csv'), index=False)

    # save room analysis results
    rooms_analysis.to_csv(output_file.replace(
        '.csv', '_rooms_analysis.csv'), index=False)

    print(f"\n=== improved data preprocessing completed ===")
    print(f"main output file: {output_file}")
    print(
        f"room mapping file: {output_file.replace('.csv', '_room_mapping.csv')}")
    print(
        f"time mapping file: {output_file.replace('.csv', '_time_mapping.csv')}")
    print(
        f"room analysis file: {output_file.replace('.csv', '_rooms_analysis.csv')}")

    return tft_data


def create_train_val_test_split(tft_data, output_prefix, train_ratio=0.7, val_ratio=0.15):
    """
    create training, validation, test data sets
    """
    print(f"\n=== create data set split ===")

    # split by time order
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

    print(
        f"training set: {len(train_data)} records ({len(train_times)} time points)")
    print(
        f"validation set: {len(val_data)} records ({len(val_times)} time points)")
    print(
        f"test set: {len(test_data)} records ({len(test_times)} time points)")

    # save split data
    train_data.to_csv(f"{output_prefix}_train.csv", index=False)
    val_data.to_csv(f"{output_prefix}_val.csv", index=False)
    test_data.to_csv(f"{output_prefix}_test.csv", index=False)

    print(f"training data: {output_prefix}_train.csv")
    print(f"validation data: {output_prefix}_val.csv")
    print(f"test data: {output_prefix}_test.csv")


if __name__ == '__main__':
    # use improved room selection strategy to process temperature data
    print("=== use improved room selection strategy ===")

    # custom configuration
    custom_config = ROOM_SELECTION_CONFIG.copy()
    custom_config['min_completeness'] = 0.7
    custom_config['min_data_points'] = 1000
    custom_config['max_rooms'] = None  # no limit on room number
    custom_config['min_rooms'] = 3

    output_file = 'tft_data_temp_improved.csv'

    # prepare data
    tft_data = prepare_tft_data_improved(
        input_file='C27_2025_IAQ_data_wide_merged.csv',
        output_file=output_file,
        target_variable='Temp',
        config=custom_config
    )

    if tft_data is not None:
        # create data set split
        create_train_val_test_split(
            tft_data=tft_data,
            output_prefix='tft_data_temp_improved'
        )

        print("\n=== processing completed ===")
        print("improved room selection strategy applied, data processing completed!")
    else:
        print("data processing failed!")
