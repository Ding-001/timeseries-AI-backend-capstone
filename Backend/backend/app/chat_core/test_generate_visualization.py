from generate_visualization import generate_visualization
import json

# Test case 1: Time series data (should suggest line chart)
data1 = [
    {"date": "2020", "value": 800},
    {"date": "2021", "value": 850},
    {"date": "2022", "value": 900},
    {"date": "2023", "value": 950},
    {"date": "2024", "value": 1000}
]
user_instruction1 = "Show the annual pork production from 2020 to 2024."

# Test case 2: Categorical data (should suggest bar or pie chart)
data2 = [
    {"category": "A", "count": 30},
    {"category": "B", "count": 50},
    {"category": "C", "count": 20}
]
user_instruction2 = "Visualize the distribution of categories."

# Test case 3: User specifies chart type
user_instruction3 = "Please use a bar chart to show monthly sales."
data3 = [
    {"month": "Jan", "sales": 120},
    {"month": "Feb", "sales": 150},
    {"month": "Mar", "sales": 170}
]

# Test case 4: Proportion data (should suggest pie chart)
data4 = [
    {"type": "Apple", "percent": 40},
    {"type": "Banana", "percent": 35},
    {"type": "Orange", "percent": 25}
]
user_instruction4 = "Show the proportion of each fruit type."

# Run all test cases
cases = [
    (data1, user_instruction1),
    (data2, user_instruction2),
    (data3, user_instruction3),
    (data4, user_instruction4)
]

for i, (data, instruction) in enumerate(cases, 1):
    print(f"\n=== Test Case {i} ===")
    option = generate_visualization(data, instruction)
    if option:
        print(json.dumps(option, indent=2, ensure_ascii=False))
    else:
        print("❌ Failed to generate ECharts option") 