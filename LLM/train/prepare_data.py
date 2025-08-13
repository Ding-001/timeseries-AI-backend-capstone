#!/usr/bin/env python3
"""
Prepare IAQ data for model fine-tuning
Convert CSV data to instruction fine-tuning format
"""
import pandas as pd
import json
import random
from pathlib import Path
from typing import List, Dict

class IAQDataProcessor:
    def __init__(self, csv_path: str):
        self.df = pd.read_csv(csv_path)
        self.df['Timeslot'] = pd.to_datetime(self.df['Timeslot'])
        print(f"Loading data: {len(self.df)} rows")
        
    def generate_qa_pairs(self) -> List[Dict]:
        """Generate Q&A pairs"""
        qa_pairs = []
        
        # 1. Current value queries - moderate amount, quick training
        for _ in range(1000):
            row = self.df.sample(1).iloc[0]
            question = random.choice([
                f"What is the {row['Metric']} in room {row['SpaceIdentifier']} at {row['Timeslot']}?",
                f"Tell me the {row['Metric']} value for {row['SpaceIdentifier']} on {row['Timeslot'].date()}",
                f"Room {row['SpaceIdentifier']} {row['Metric']} reading at {row['Timeslot'].strftime('%H:%M')}?",
                f"Show me {row['Metric']} data for {row['SpaceIdentifier']} at {row['Timeslot'].strftime('%Y-%m-%d %H:%M')}",
                f"What was the {row['Metric']} level in {row['SpaceIdentifier']} on {row['Timeslot'].strftime('%B %d')}?",
                f"Check {row['SpaceIdentifier']} {row['Metric']} reading for {row['Timeslot'].date()}"
            ])
            answer = f"The {row['Metric']} in room {row['SpaceIdentifier']} at {row['Timeslot']} is {row['Value']:.1f}."
            qa_pairs.append({"instruction": question, "output": answer})
        
        # 2. Statistical analysis - use all rooms
        rooms = self.df['SpaceIdentifier'].unique()
        metrics = self.df['Metric'].unique()
        
        for room in rooms:  # Use all rooms, not just first 5
            for metric in metrics:
                room_data = self.df[(self.df['SpaceIdentifier'] == room) & (self.df['Metric'] == metric)]
                if len(room_data) > 0:
                    avg_val = room_data['Value'].mean()
                    max_val = room_data['Value'].max()
                    min_val = room_data['Value'].min()
                    std_val = room_data['Value'].std()
                    
                    # Basic statistics
                    qa_pairs.append({
                        "instruction": f"What is the average {metric} in room {room}?",
                        "output": f"The average {metric} in room {room} is {avg_val:.1f}."
                    })
                    qa_pairs.append({
                        "instruction": f"What are the max and min {metric} values in {room}?",
                        "output": f"In room {room}, the maximum {metric} is {max_val:.1f} and minimum is {min_val:.1f}."
                    })
                    # New statistical questions
                    qa_pairs.append({
                        "instruction": f"How variable is the {metric} in {room}?",
                        "output": f"The {metric} in {room} has a standard deviation of {std_val:.1f}, ranging from {min_val:.1f} to {max_val:.1f}."
                    })
                    qa_pairs.append({
                        "instruction": f"Summarize {metric} statistics for {room}",
                        "output": f"Room {room} {metric} statistics: Average {avg_val:.1f}, Range {min_val:.1f}-{max_val:.1f}, Standard deviation {std_val:.1f}."
                    })
        
        # 3. Comparative analysis - moderate amount
        for _ in range(300):  # Control to 300
            two_rooms = random.sample(list(rooms), 2)
            metric = random.choice(list(metrics))
            room1_data = self.df[(self.df['SpaceIdentifier'] == two_rooms[0]) & (self.df['Metric'] == metric)]
            room2_data = self.df[(self.df['SpaceIdentifier'] == two_rooms[1]) & (self.df['Metric'] == metric)]
            
            if len(room1_data) > 0 and len(room2_data) > 0:
                avg1 = room1_data['Value'].mean()
                avg2 = room2_data['Value'].mean()
                max1 = room1_data['Value'].max()
                max2 = room2_data['Value'].max()
                comparison = "higher" if avg1 > avg2 else "lower"
                diff = abs(avg1 - avg2)
                
                # Multiple types of comparison questions
                question_type = random.choice(['basic', 'detailed', 'which_better', 'difference'])
                
                if question_type == 'basic':
                    qa_pairs.append({
                        "instruction": f"Compare the {metric} between {two_rooms[0]} and {two_rooms[1]}",
                        "output": f"Room {two_rooms[0]} has an average {metric} of {avg1:.1f}, which is {comparison} than room {two_rooms[1]}'s {avg2:.1f}."
                    })
                elif question_type == 'detailed':
                    qa_pairs.append({
                        "instruction": f"Which room has better {metric} levels: {two_rooms[0]} or {two_rooms[1]}?",
                        "output": f"Between {two_rooms[0]} (avg: {avg1:.1f}, max: {max1:.1f}) and {two_rooms[1]} (avg: {avg2:.1f}, max: {max2:.1f}), room {two_rooms[1] if avg1 > avg2 and metric in ['CO2'] else two_rooms[0]} has better {metric} levels."
                    })
                elif question_type == 'which_better':
                    qa_pairs.append({
                        "instruction": f"What's the difference in {metric} between {two_rooms[0]} and {two_rooms[1]}?",
                        "output": f"The {metric} difference between {two_rooms[0]} and {two_rooms[1]} is {diff:.1f} units, with {two_rooms[0]} having {avg1:.1f} and {two_rooms[1]} having {avg2:.1f}."
                    })
                else:  # Difference
                    qa_pairs.append({
                        "instruction": f"How do {two_rooms[0]} and {two_rooms[1]} compare in terms of {metric}?",
                        "output": f"Comparing {metric}: {two_rooms[0]} averages {avg1:.1f} while {two_rooms[1]} averages {avg2:.1f}, showing {two_rooms[0]} is {comparison} by {diff:.1f} units."
                    })
        
        # 4. Time trends - expand to all rooms
        for room in rooms:  # All rooms
            for metric in metrics:
                room_metric_data = self.df[(self.df['SpaceIdentifier'] == room) & (self.df['Metric'] == metric)]
                if len(room_metric_data) > 10:
                    recent = room_metric_data.nlargest(5, 'Timeslot')['Value'].mean()
                    older = room_metric_data.nsmallest(5, 'Timeslot')['Value'].mean()
                    trend = "increasing" if recent > older else "decreasing"
                    change = abs(recent - older)
                    
                    # Multiple trend questions
                    qa_pairs.append({
                        "instruction": f"What is the trend of {metric} in room {room}?",
                        "output": f"The {metric} in room {room} shows a {trend} trend, from {older:.1f} to {recent:.1f}."
                    })
                    qa_pairs.append({
                        "instruction": f"How has {metric} changed over time in {room}?",
                        "output": f"Over time, {metric} in {room} has {trend} by {change:.1f} units, from an early average of {older:.1f} to a recent average of {recent:.1f}."
                    })
                    
                    # Time period queries
                    if len(room_metric_data) > 50:
                        mid_data = room_metric_data.iloc[len(room_metric_data)//3:2*len(room_metric_data)//3]
                        mid_avg = mid_data['Value'].mean()
                        qa_pairs.append({
                            "instruction": f"What was the {metric} pattern in {room} during the monitoring period?",
                            "output": f"{room} {metric} pattern: Started at {older:.1f}, averaged {mid_avg:.1f} in the middle period, and ended at {recent:.1f}."
                        })
        
        # 5. Anomaly detection
        for metric in metrics:
            metric_data = self.df[self.df['Metric'] == metric]
            if len(metric_data) > 0:
                threshold = metric_data['Value'].quantile(0.95)
                anomalies = metric_data[metric_data['Value'] > threshold]
                if len(anomalies) > 0:
                    sample = anomalies.sample(min(3, len(anomalies)))
                    qa_pairs.append({
                        "instruction": f"Are there any abnormal {metric} readings?",
                        "output": f"Yes, abnormal {metric} readings detected. For example, room {sample.iloc[0]['SpaceIdentifier']} had {sample.iloc[0]['Value']:.1f} at {sample.iloc[0]['Timeslot']}, which exceeds the normal threshold of {threshold:.1f}."
                    })
        
        # 6. Prediction-related Q&A pairs
        for room in rooms[:5]:  # Select a few rooms
            for metric in metrics:
                room_data = self.df[(self.df['SpaceIdentifier'] == room) & (self.df['Metric'] == metric)]
                if len(room_data) > 100:  # Have enough data for prediction
                    # Time pattern prediction
                    hourly_avg = room_data.groupby(room_data['Timeslot'].dt.hour)['Value'].mean()
                    if len(hourly_avg) > 5:
                        peak_hour = hourly_avg.idxmax()
                        peak_value = hourly_avg.max()
                        low_hour = hourly_avg.idxmin()
                        low_value = hourly_avg.min()
                        
                        qa_pairs.append({
                            "instruction": f"When is {metric} typically highest in {room}?",
                            "output": f"Based on historical patterns, {metric} in {room} is typically highest around {peak_hour}:00 with an average of {peak_value:.1f}."
                        })
                        qa_pairs.append({
                            "instruction": f"Predict {metric} levels in {room} at {peak_hour}:00 tomorrow",
                            "output": f"Based on historical patterns, {metric} in {room} at {peak_hour}:00 is likely to be around {peak_value:.1f}, which is the typical peak time."
                        })
                        qa_pairs.append({
                            "instruction": f"What can we expect for {metric} in {room} during off-peak hours?",
                            "output": f"During off-peak hours (around {low_hour}:00), {metric} in {room} typically drops to around {low_value:.1f}."
                        })
                    
                    # Trend prediction
                    recent_week = room_data.tail(7*24)  # Last week's data
                    if len(recent_week) > 20:
                        recent_avg = recent_week['Value'].mean()
                        overall_avg = room_data['Value'].mean()
                        trend_direction = "increase" if recent_avg > overall_avg else "decrease"
                        
                        qa_pairs.append({
                            "instruction": f"What might happen to {metric} in {room} next week?",
                            "output": f"Based on recent trends, {metric} in {room} may continue to {trend_direction}. Recent average is {recent_avg:.1f} compared to overall average of {overall_avg:.1f}."
                        })

        # 7. Comfort assessment
        comfort_rules = {
            "Temperature": (20, 24),
            "Humidity": (40, 60),
            "CO2": (0, 1000)
        }
        
        for room in rooms[:5]:
            comfort_status = []
            for metric, (low, high) in comfort_rules.items():
                metric_data = self.df[(self.df['SpaceIdentifier'] == room) & (self.df['Metric'] == metric)]
                if len(metric_data) > 0:
                    avg = metric_data['Value'].mean()
                    if low <= avg <= high:
                        comfort_status.append(f"{metric} is comfortable ({avg:.1f})")
                    else:
                        comfort_status.append(f"{metric} is uncomfortable ({avg:.1f})")
            
            if comfort_status:
                qa_pairs.append({
                    "instruction": f"Is room {room} comfortable?",
                    "output": f"Room {room} comfort analysis: " + ", ".join(comfort_status)
                })
        
        print(f"Generated {len(qa_pairs)} question-answer pairs")
        return qa_pairs
    
    def save_dataset(self, output_path: str):
        """Save in training format"""
        qa_pairs = self.generate_qa_pairs()
        
        # Alpaca format
        with open(output_path, 'w', encoding='utf-8') as f:
            for qa in qa_pairs:
                qa['input'] = ""  # Alpaca format requires input field
                f.write(json.dumps(qa, ensure_ascii=False) + '\n')
        
        print(f"Dataset saved to: {output_path}")
        
        # Split training and validation sets
        random.shuffle(qa_pairs)
        split_idx = int(len(qa_pairs) * 0.9)
        train_data = qa_pairs[:split_idx]
        val_data = qa_pairs[split_idx:]
        
        train_path = output_path.replace('.jsonl', '_train.jsonl')
        val_path = output_path.replace('.jsonl', '_val.jsonl')
        
        with open(train_path, 'w', encoding='utf-8') as f:
            for qa in train_data:
                f.write(json.dumps(qa, ensure_ascii=False) + '\n')
        
        with open(val_path, 'w', encoding='utf-8') as f:
            for qa in val_data:
                f.write(json.dumps(qa, ensure_ascii=False) + '\n')
        
        print(f"Training set: {len(train_data)} samples -> {train_path}")
        print(f"Validation set: {len(val_data)} samples -> {val_path}")

if __name__ == "__main__":
    processor = IAQDataProcessor(
        "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    )
    processor.save_dataset("iaq_dataset.jsonl")