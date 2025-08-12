#!/usr/bin/env python3
"""
Test Configuration - Centralized test settings
"""

# API Configuration
BASE_URL = "https://semester-nearly-cult-twelve.trycloudflare.com/v1"
LOCAL_URL = "http://localhost:8090/v1"  # Fallback
API_KEY = "test-key"
MODEL_NAME = "iaq-model"

# Test Settings
REQUEST_TIMEOUT = 10  # seconds
MAX_RESPONSE_TIME = 5  # seconds for performance tests
DEFAULT_MAX_TOKENS = 100
DEFAULT_TEMPERATURE = 0.1

# Test thresholds
PASS_THRESHOLD = {
    "api_compatibility": 100,  # Must be 100%
    "iaq_knowledge": 80,       # 80% accuracy
    "integration": 90,         # 90% success
    "performance": 95,         # 95% within SLA
    "robustness": 80           # 80% graceful handling
}

# IAQ Knowledge test data
IAQ_TEST_CASES = [
    # CO2 Knowledge
    {"question": "What does CO2 400ppm mean?", "keywords": ["good", "normal", "outdoor", "fresh"]},
    {"question": "What happens when CO2 is 1200ppm?", "keywords": ["high", "poor", "ventilation", "stuffy"]},
    {"question": "What is the ideal CO2 level indoors?", "keywords": ["400", "800", "below", "ppm"]},
    {"question": "Is CO2 800ppm good or bad?", "keywords": ["acceptable", "moderate", "ok", "reasonable"]},
    
    # Temperature & Humidity
    {"question": "What temperature is comfortable indoors?", "keywords": ["20", "22", "24", "celsius"]},
    {"question": "What does 50% humidity mean?", "keywords": ["moisture", "water", "comfortable", "air"]},
    {"question": "Is 30% humidity too low?", "keywords": ["dry", "low", "uncomfortable", "skin"]},
    
    # IAQ Factors
    {"question": "What affects indoor air quality?", "keywords": ["CO2", "temperature", "humidity", "occupancy"]},
    {"question": "How does occupancy affect air quality?", "keywords": ["people", "breathing", "CO2", "increase"]},
    {"question": "Why is ventilation important for IAQ?", "keywords": ["fresh", "air", "CO2", "outdoor"]},
    
    # Room Data (from training)
    {"question": "What is the CO2 in room K-C27-106?", "keywords": ["room", "K-C27-106", "CO2", "level"]},
    {"question": "How is the temperature in room K-C27-108?", "keywords": ["room", "K-C27-108", "temperature"]},
    {"question": "Is room K-C27-110 comfortable?", "keywords": ["room", "K-C27-110", "comfortable", "comfort"]},
    
    # General IAQ
    {"question": "What is IAQ?", "keywords": ["indoor", "air", "quality"]},
    {"question": "Why monitor indoor air quality?", "keywords": ["health", "comfort", "productivity", "well-being"]}
]

# Edge cases for robustness testing
EDGE_CASES = [
    {"input": "", "description": "Empty input"},
    {"input": "Invalid room X-999 data", "description": "Invalid room"},
    {"input": "asdfgh random text", "description": "Nonsense input"},
    {"input": "Room temperature -50 degrees", "description": "Impossible value"},
    {"input": "CO2 level 50000 ppm", "description": "Extreme value"},
    {"input": "What is the CO2?", "description": "Incomplete question"},
    {"input": "Room air bad why?", "description": "Poor grammar"},
    {"input": "Temperature humidity CO2 occupancy all data everything", "description": "Overloaded request"}
]