#!/usr/bin/env python3
"""
Generate Enhanced IAQ Knowledge Dataset
Based on ASHRAE, WHO, EPA standards and best practices
"""
import json
import random
from typing import List, Dict

class IAQKnowledgeGenerator:
    def __init__(self):
        # CO2 Standards (based on ASHRAE, EPA guidelines)
        self.co2_thresholds = {
            "excellent": (300, 400),  # Outdoor levels
            "good": (400, 800),       # Good IAQ marker
            "acceptable": (800, 1000), # ASHRAE acceptable
            "poor": (1000, 1100),     # Complaints may occur
            "concerning": (1100, 3000), # Requires action
            "dangerous": (3000, 30000)  # Health risks
        }
        
        # Temperature Standards (ASHRAE)
        self.temp_comfort = {
            "winter": {"min": 68, "max": 75, "optimal": 70},  # °F
            "summer": {"min": 73, "max": 79, "optimal": 75},  # °F
            "celsius_winter": {"min": 20, "max": 24, "optimal": 21},
            "celsius_summer": {"min": 23, "max": 26, "optimal": 24}
        }
        
        # Humidity Standards (EPA, ASHRAE)
        self.humidity_comfort = {
            "too_low": (0, 30),      # Dry, airborne transmission
            "optimal": (30, 60),     # Comfort zone
            "acceptable": (20, 60),  # Extended range
            "too_high": (60, 100)    # Mold growth risk
        }
        
        self.room_names = [
            "K-C27-106", "K-C27-107", "K-C27-108", "K-C27-109", "K-C27-110",
            "K-C27-G03", "K-C27-G07", "K-C27-G18", "K-C27-G02"
        ]

    def generate_co2_knowledge(self) -> List[Dict]:
        """Generate CO2 concept and threshold knowledge"""
        data = []
        
        # Basic CO2 concepts
        basic_concepts = [
            {
                "instruction": "What does CO2 400ppm mean?",
                "output": "CO2 400ppm indicates excellent indoor air quality, equivalent to outdoor levels. This suggests optimal ventilation and minimal occupancy impact."
            },
            {
                "instruction": "What is good CO2 level indoors?",
                "output": "Good CO2 levels indoors are between 400-800ppm. Levels below 800ppm are considered a marker for good indoor air quality with adequate ventilation."
            },
            {
                "instruction": "When should I worry about CO2 levels?",
                "output": "CO2 levels above 1000ppm may cause complaints and indicate poor ventilation. Levels above 1100ppm require immediate attention to improve air circulation."
            },
            {
                "instruction": "What causes high CO2 indoors?",
                "output": "High indoor CO2 is caused by people breathing in poorly ventilated spaces. Each person exhales about 15-20 cubic feet per hour of CO2, requiring adequate fresh air exchange."
            },
            {
                "instruction": "Why is CO2 monitoring important?",
                "output": "CO2 monitoring serves as an indicator of ventilation adequacy. It helps ensure proper fresh air distribution (15-20 CFM per person) and indicates when spaces need better air circulation."
            }
        ]
        
        # CO2 threshold judgments
        threshold_examples = [
            (450, "excellent", "450ppm CO2 is excellent, very close to outdoor levels"),
            (650, "good", "650ppm CO2 is good, indicates adequate ventilation"),
            (800, "acceptable", "800ppm CO2 is at the upper limit of good air quality"),
            (950, "acceptable", "950ppm CO2 is acceptable but approaching the threshold where complaints may occur"),
            (1050, "poor", "1050ppm CO2 is poor and may cause drowsiness or complaints, ventilation needed"),
            (1200, "concerning", "1200ppm CO2 is concerning and requires immediate ventilation improvement"),
            (2000, "bad", "2000ppm CO2 is bad and may cause significant discomfort and health effects")
        ]
        
        for co2_level, quality, explanation in threshold_examples:
            data.append({
                "instruction": f"Is CO2 {co2_level}ppm good or bad?",
                "output": f"{co2_level}ppm CO2 is {quality}. {explanation}."
            })
            
        # Add basic concepts
        data.extend(basic_concepts)
        
        return data

    def generate_temperature_knowledge(self) -> List[Dict]:
        """Generate temperature comfort knowledge"""
        data = []
        
        # Basic temperature concepts
        basic_concepts = [
            {
                "instruction": "What is comfortable indoor temperature?",
                "output": "Comfortable indoor temperature is 68-75°F (20-24°C) in winter and 73-79°F (23-26°C) in summer, according to ASHRAE guidelines."
            },
            {
                "instruction": "Why does temperature affect comfort?",
                "output": "Temperature affects human thermal comfort and productivity. Too hot causes discomfort and fatigue, while too cold reduces dexterity and concentration."
            },
            {
                "instruction": "What is the optimal office temperature?",
                "output": "The optimal office temperature is around 70-72°F (21-22°C). This balances comfort for most people while maintaining energy efficiency."
            }
        ]
        
        # Temperature judgment examples
        temp_examples = [
            (18, "cold", "18°C (64°F) is cold for indoor comfort, may cause discomfort"),
            (21, "comfortable", "21°C (70°F) is comfortable and within ASHRAE guidelines"),
            (24, "comfortable", "24°C (75°F) is comfortable, at the upper range for winter settings"),
            (27, "warm", "27°C (81°F) is warm and may cause discomfort, cooling recommended"),
            (30, "hot", "30°C (86°F) is hot and uncomfortable for most people, requires cooling"),
            (35, "excessive", "35°C (95°F) is excessively hot and poses heat stress risk")
        ]
        
        for temp, comfort, explanation in temp_examples:
            data.append({
                "instruction": f"Is {temp}°C comfortable?",
                "output": f"{temp}°C is {comfort}. {explanation}."
            })
            data.append({
                "instruction": f"How does {temp}°C feel indoors?",
                "output": f"{temp}°C feels {comfort} indoors. {explanation}."
            })
        
        data.extend(basic_concepts)
        return data

    def generate_humidity_knowledge(self) -> List[Dict]:
        """Generate humidity knowledge"""
        data = []
        
        # Basic humidity concepts
        basic_concepts = [
            {
                "instruction": "What is ideal humidity indoors?",
                "output": "Ideal indoor humidity is between 30-60% relative humidity. This range prevents mold growth while avoiding excessive dryness that facilitates airborne transmission of germs."
            },
            {
                "instruction": "Why is humidity control important?",
                "output": "Humidity control is important because levels above 60% support mold growth causing health issues, while levels below 30% facilitate airborne virus transmission and cause discomfort."
            },
            {
                "instruction": "What does 50% humidity mean?",
                "output": "50% humidity means the air contains 50% of the maximum moisture it can hold at that temperature. This is within the optimal comfort range of 30-60%."
            }
        ]
        
        # Humidity judgment examples
        humidity_examples = [
            (20, "too low", "20% humidity is too low, may cause dry skin and facilitate airborne transmission"),
            (35, "good", "35% humidity is good and within the comfort zone"),
            (45, "ideal", "45% humidity is ideal for comfort and health"),
            (55, "comfortable", "55% humidity is comfortable and at the upper range of optimal"),
            (70, "too high", "70% humidity is too high and may support mold growth"),
            (80, "excessive", "80% humidity is excessive and creates risk of mold and discomfort")
        ]
        
        for humidity, level, explanation in humidity_examples:
            data.append({
                "instruction": f"Is {humidity}% humidity good?",
                "output": f"{humidity}% humidity is {level}. {explanation}."
            })
            data.append({
                "instruction": f"How does {humidity}% humidity affect comfort?",
                "output": f"{humidity}% humidity is {level} for comfort. {explanation}."
            })
        
        data.extend(basic_concepts)
        return data

    def generate_comparative_analysis(self) -> List[Dict]:
        """Generate comparative analysis examples"""
        data = []
        
        # CO2 comparisons
        co2_comparisons = [
            (600, 1000, "Room A (600ppm CO2) is better than Room B (1000ppm CO2). Room A has good air quality while Room B is at the threshold where complaints may occur."),
            (450, 800, "Room A (450ppm CO2) is better than Room B (800ppm CO2). Room A has excellent air quality close to outdoor levels, while Room B is acceptable but at the upper limit."),
            (1200, 900, "Room A (1200ppm CO2) is worse than Room B (900ppm CO2). Room A requires immediate ventilation improvement while Room B is still acceptable."),
        ]
        
        for co2_a, co2_b, explanation in co2_comparisons:
            data.append({
                "instruction": f"Compare air quality: Room A has {co2_a}ppm CO2, Room B has {co2_b}ppm CO2",
                "output": explanation
            })
        
        # Multi-factor assessments
        multi_factor_examples = [
            {
                "instruction": "Room has 22°C, 45% humidity, 500ppm CO2. Overall assessment?",
                "output": "This room has excellent conditions: 22°C is comfortable (within ASHRAE guidelines), 45% humidity is ideal (30-60% range), and 500ppm CO2 indicates good ventilation. Overall assessment: excellent air quality."
            },
            {
                "instruction": "Analyze room conditions: 28°C, 70% humidity, 1100ppm CO2",
                "output": "This room has multiple issues: 28°C is warm (above comfort range), 70% humidity is too high (risk of mold), and 1100ppm CO2 indicates poor ventilation. Overall assessment: poor conditions requiring cooling, dehumidification, and ventilation improvement."
            },
            {
                "instruction": "Rate air quality: 24°C, 35% humidity, 750ppm CO2",
                "output": "This room has good conditions: 24°C is comfortable (within range), 35% humidity is good (optimal range), and 750ppm CO2 indicates adequate ventilation. Overall assessment: good air quality."
            }
        ]
        
        data.extend(multi_factor_examples)
        
        return data

    def generate_educational_content(self) -> List[Dict]:
        """Generate educational IAQ content"""
        data = []
        
        educational_topics = [
            {
                "instruction": "What is IAQ?",
                "output": "IAQ stands for Indoor Air Quality. It refers to the air quality within buildings and structures as it relates to health and comfort of occupants. Key factors include CO2, temperature, humidity, and pollutants."
            },
            {
                "instruction": "What affects indoor air quality?",
                "output": "Indoor air quality is affected by CO2 levels (from occupants breathing), temperature, humidity, ventilation rate, outdoor air pollution, and indoor sources like cleaning products or materials."
            },
            {
                "instruction": "How to improve indoor air quality?",
                "output": "Improve indoor air quality by: increasing ventilation (15-20 CFM per person), controlling humidity (30-60%), maintaining comfortable temperature, using air filters, removing pollution sources, and monitoring CO2 levels."
            },
            {
                "instruction": "What sensors measure IAQ?",
                "output": "IAQ sensors measure CO2 (ventilation indicator), temperature and humidity (comfort), PM2.5/PM10 (particles), VOCs (volatile organic compounds), and sometimes NO2, formaldehyde, or other specific pollutants."
            },
            {
                "instruction": "Benefits of good indoor air quality",
                "output": "Good indoor air quality provides better health (reduced respiratory issues), improved comfort, increased productivity and concentration, better sleep quality, and reduced risk of airborne disease transmission."
            },
            {
                "instruction": "Signs of poor air quality",
                "output": "Signs of poor air quality include stuffiness, headaches, drowsiness, eye irritation, difficulty concentrating, unusual odors, excessive humidity/dryness, or frequent respiratory symptoms among occupants."
            },
            {
                "instruction": "Why monitor occupancy for IAQ?",
                "output": "Monitoring occupancy helps predict CO2 levels since each person exhales about 15-20 cubic feet of CO2 per hour. Higher occupancy requires more ventilation to maintain good air quality and comfort."
            },
            {
                "instruction": "What is demand controlled ventilation?",
                "output": "Demand Controlled Ventilation (DCV) uses CO2 sensors to estimate occupancy and adjust ventilation accordingly. It saves energy by providing more air to occupied spaces and less to unoccupied areas, averaging 17.8% energy savings."
            }
        ]
        
        data.extend(educational_topics)
        return data

    def generate_troubleshooting_scenarios(self) -> List[Dict]:
        """Generate troubleshooting and recommendation scenarios"""
        data = []
        
        scenarios = [
            {
                "instruction": "CO2 is 1500ppm. What should be done?",
                "output": "CO2 at 1500ppm requires immediate action: open windows, increase mechanical ventilation, reduce occupancy if possible, and check HVAC system operation. This level may cause significant discomfort and drowsiness."
            },
            {
                "instruction": "Room feels stuffy but temperature is normal. Why?",
                "output": "A stuffy feeling with normal temperature usually indicates high CO2 levels from poor ventilation. Check CO2 levels and increase fresh air exchange through windows or HVAC system adjustment."
            },
            {
                "instruction": "Humidity is 75%. What problems could occur?",
                "output": "75% humidity is too high and can cause: mold growth, dust mite proliferation, musty odors, condensation on surfaces, discomfort, and potential respiratory issues. Use dehumidification and increase ventilation."
            },
            {
                "instruction": "How often should air quality be checked?",
                "output": "Air quality should be monitored continuously with sensors, or checked manually at least daily in occupied spaces. Critical areas like classrooms or offices benefit from real-time CO2 monitoring for ventilation control."
            },
            {
                "instruction": "Winter air feels dry. What humidity level is needed?",
                "output": "Dry winter air should be humidified to 30-40% relative humidity minimum. Below 30% causes discomfort, static electricity, and increased airborne transmission of viruses. Use humidifiers while maintaining ventilation."
            }
        ]
        
        data.extend(scenarios)
        return data

    def generate_room_specific_applications(self) -> List[Dict]:
        """Generate room-specific IAQ applications using actual room data"""
        data = []
        
        room_scenarios = []
        
        # Generate scenarios for specific rooms
        for room in self.room_names[:5]:  # Use first 5 rooms
            # Good conditions
            room_scenarios.append({
                "instruction": f"Is room {room} comfortable with 22°C, 45% humidity, 600ppm CO2?",
                "output": f"Yes, room {room} is comfortable. 22°C is within optimal range, 45% humidity is ideal, and 600ppm CO2 indicates good ventilation. These conditions meet ASHRAE standards for comfort and air quality."
            })
            
            # Problem identification
            room_scenarios.append({
                "instruction": f"Room {room} has 1200ppm CO2. What's wrong?",
                "output": f"Room {room} has poor ventilation with 1200ppm CO2 exceeding the 1000ppm threshold. This may cause complaints and drowsiness. Increase ventilation rate, check HVAC operation, or reduce occupancy."
            })
            
        data.extend(room_scenarios)
        return data

    def generate_complete_dataset(self) -> List[Dict]:
        """Generate complete enhanced IAQ dataset"""
        dataset = []
        
        print("Generating CO2 knowledge...")
        dataset.extend(self.generate_co2_knowledge())
        
        print("Generating temperature knowledge...")
        dataset.extend(self.generate_temperature_knowledge())
        
        print("Generating humidity knowledge...")
        dataset.extend(self.generate_humidity_knowledge())
        
        print("Generating comparative analysis...")
        dataset.extend(self.generate_comparative_analysis())
        
        print("Generating educational content...")
        dataset.extend(self.generate_educational_content())
        
        print("Generating troubleshooting scenarios...")
        dataset.extend(self.generate_troubleshooting_scenarios())
        
        print("Generating room-specific applications...")
        dataset.extend(self.generate_room_specific_applications())
        
        # Add input field for consistency
        for item in dataset:
            item["input"] = ""
            
        return dataset

def main():
    generator = IAQKnowledgeGenerator()
    dataset = generator.generate_complete_dataset()
    
    print(f"\nGenerated {len(dataset)} enhanced IAQ knowledge samples")
    
    # Save enhanced dataset
    output_file = "enhanced_iaq_knowledge.jsonl"
    with open(output_file, 'w') as f:
        for item in dataset:
            f.write(json.dumps(item) + '\n')
    
    print(f"Saved to {output_file}")
    
    # Show sample
    print(f"\nSample entries:")
    for i in range(min(3, len(dataset))):
        print(f"\n{i+1}. Q: {dataset[i]['instruction']}")
        print(f"   A: {dataset[i]['output'][:100]}...")

if __name__ == "__main__":
    main()