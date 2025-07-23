# API 详细文档

## 概述

本文档详细描述了DeepSeek IAQ Insight Analyzer的所有API端点、请求格式、响应结构和使用示例。

## 基础信息

- **Base URL**: `http://localhost:8001`
- **API Version**: v1
- **Content-Type**: `application/json`
- **Authentication**: 无需认证（本地部署）

## 核心端点

### 1. 健康检查

**GET** `/health`

检查系统健康状态和可用性。

#### 响应

```json
{
    "status": "healthy",
    "services": {
        "ollama": "connected",
        "chromadb": "connected",
        "model_loaded": true
    },
    "system_info": {
        "current_model": "deepseek-r1-distill-qwen-7b",
        "available_memory": "12.5 GB",
        "uptime_seconds": 3600
    },
    "timestamp": "2024-01-20T10:30:00Z"
}
```

---

### 2. 深度洞察分析

**POST** `/api/insights/deep-analysis`

核心功能：生成有趣的、出乎意料但可信的建筑环境洞察。

#### 请求体

```json
{
    "current_data": {
        "temperature": [22.5, 23.1, 23.8, 24.2, 24.1],
        "co2": [450, 520, 680, 750, 820],
        "humidity": [45, 47, 49, 52, 50],
        "occupancy": [12, 18, 25, 28, 24],
        "timestamps": ["09:00", "10:00", "11:00", "12:00", "13:00"]
    },
    "historical_data": [
        {
            "date": "2024-01-19",
            "avg_temperature": 23.2,
            "avg_co2": 650,
            "peak_occupancy": 30
        }
    ],
    "prediction_data": [
        {
            "future_time": "14:00",
            "predicted_co2": 900,
            "confidence": 0.85
        }
    ],
    "building_context": {
        "building_type": "office tower",
        "location": "Sydney CBD",
        "floor_area": "25000 m²",
        "occupancy": "850 people",
        "hvac_system": "VAV with central plant",
        "building_age": "15 years",
        "green_rating": "5 star NABERS"
    },
    "insight_focus": "patterns",
    "surprise_level": "balanced"
}
```

#### 参数说明

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `current_data` | Object | ✅ | 当前传感器数据 |
| `historical_data` | Array | ❌ | 历史数据（用于趋势分析） |
| `prediction_data` | Array | ❌ | 预测数据（用于前瞻性洞察） |
| `building_context` | Object | ✅ | 建筑上下文信息 |
| `insight_focus` | String | ❌ | 洞察重点：`comprehensive`、`patterns`、`efficiency`、`comfort` |
| `surprise_level` | String | ❌ | 惊喜程度：`conservative`、`balanced`、`high`、`very_high` |

#### 响应

```json
{
    "insights": [
        {
            "type": "temporal_paradox",
            "title": "The Tuesday Temperature Phenomenon",
            "insight": "Analysis reveals that Tuesday consistently shows 0.8°C higher temperatures compared to other weekdays, despite identical occupancy patterns and HVAC schedules. This unexpected thermal anomaly suggests a hidden factor: the building's thermal mass stores heat from Monday's extended cleaning activities, creating a delayed thermal rebound effect that peaks on Tuesday mornings.",
            "surprise_factor": "high",
            "confidence_score": 0.85,
            "business_impact": {
                "energy_waste_aud": 12000,
                "productivity_loss_aud": 8500,
                "comfort_complaints": 15,
                "annual_cost_impact": 45000
            },
            "evidence": [
                "6-week temperature data analysis showing consistent Tuesday peak",
                "HVAC schedule correlation study",
                "Cleaning schedule overlap analysis"
            ],
            "recommendations": [
                "Reschedule intensive cleaning to Friday afternoons",
                "Implement thermal pre-cooling on Monday nights",
                "Adjust Tuesday morning HVAC startup timing"
            ],
            "visualization_data": {
                "chart_type": "line",
                "data_points": [
                    {"day": "Monday", "temp": 22.8},
                    {"day": "Tuesday", "temp": 23.6},
                    {"day": "Wednesday", "temp": 22.9}
                ]
            }
        },
        {
            "type": "correlational_surprise",
            "title": "The Rain Productivity Paradox",
            "insight": "Counterintuitively, office productivity increases by 12% on rainy days, despite worse outdoor air quality. The mechanism: rain reduces external pollutants that typically infiltrate the building, while occupants are less likely to open windows, maintaining optimal indoor conditions.",
            "surprise_factor": "very_high",
            "confidence_score": 0.78,
            "business_impact": {
                "productivity_gain_aud": 28000,
                "reduced_sick_leave": 8,
                "air_quality_improvement": "15% better PM2.5"
            },
            "evidence": [
                "Weather-productivity correlation over 12 months",
                "Window opening sensor data",
                "Indoor air quality measurements during rain events"
            ],
            "recommendations": [
                "Maintain positive building pressure during clear days",
                "Educate occupants about window opening guidelines",
                "Consider weather-responsive ventilation controls"
            ]
        }
    ],
    "confidence_metrics": {
        "average_confidence": 0.82,
        "min_confidence": 0.78,
        "max_confidence": 0.85,
        "confidence_variance": 0.003
    },
    "knowledge_sources": [
        {
            "source": "ASHRAE Standard 62.1",
            "relevance": 0.92,
            "category": "ventilation_standards"
        },
        {
            "source": "Australian Building Codes Board",
            "relevance": 0.88,
            "category": "local_regulations"
        }
    ],
    "surprise_score": 0.78,
    "business_impact_summary": {
        "total_cost_impact": 57000,
        "total_savings_potential": 40000,
        "net_benefit": -17000,
        "impact_categories": [
            "energy_costs",
            "productivity",
            "maintenance",
            "comfort"
        ],
        "insights_with_quantified_impact": 2
    },
    "generation_metadata": {
        "generation_time_seconds": 3.2,
        "insights_generated": 2,
        "rag_sources_used": 5,
        "model_enhanced": true,
        "timestamp": "2024-01-20T10:35:00Z",
        "surprise_level": "balanced",
        "insight_focus": "patterns"
    }
}
```

---

### 3. OpenAI 兼容聊天接口

**POST** `/v1/chat/completions`

与DeepSeek R1模型进行对话，完全兼容OpenAI API格式。

#### 请求体

```json
{
    "model": "deepseek-r1-distill-qwen-7b",
    "messages": [
        {
            "role": "system",
            "content": "You are an expert building performance analyst specializing in indoor air quality. Provide insights that are surprising yet credible, with specific quantifications when possible."
        },
        {
            "role": "user",
            "content": "I have a building with CO2 levels that spike to 1200ppm every Tuesday at 2pm, but only 800ppm on other days at the same time. What could cause this pattern?"
        }
    ],
    "temperature": 0.7,
    "max_tokens": 1024,
    "top_p": 0.95,
    "stream": false
}
```

#### 参数说明

| 参数 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| `model` | String | ✅ | - | 模型名称 |
| `messages` | Array | ✅ | - | 对话消息列表 |
| `temperature` | Float | ❌ | 0.7 | 创造性控制 (0.0-2.0) |
| `max_tokens` | Integer | ❌ | 1024 | 最大生成token数 |
| `top_p` | Float | ❌ | 0.95 | 核采样参数 |
| `stream` | Boolean | ❌ | false | 是否流式输出 |

#### 响应（非流式）

```json
{
    "id": "chatcmpl-123456789",
    "object": "chat.completion",
    "created": 1705750500,
    "model": "deepseek-r1-distill-qwen-7b",
    "choices": [
        {
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "This Tuesday 2pm CO2 spike pattern is fascinating and points to a systematic occupancy or ventilation anomaly. Here are the most likely causes:\n\n**1. Meeting Room Synchronization Effect**\nTuesdays at 2pm might coincide with recurring large meetings (weekly team meetings, board meetings) that concentrate more people in smaller spaces than typical daily patterns.\n\n**2. HVAC Maintenance Schedule**\nMany buildings schedule weekly HVAC maintenance on Tuesday mornings, potentially disrupting optimal ventilation recovery by 2pm.\n\n**3. Thermal Stack Effect Disruption**\nTuesday-specific activities (cleaning crews, maintenance, deliveries) might temporarily alter building pressure dynamics, reducing natural ventilation effectiveness.\n\nI'd recommend:\n- Check meeting room booking patterns for Tuesday 2pm\n- Review HVAC maintenance schedules \n- Monitor occupancy sensors during the spike\n\nThis 50% increase (800→1200ppm) likely costs ~$200 weekly in productivity loss due to cognitive impairment above 1000ppm."
            },
            "finish_reason": "stop"
        }
    ],
    "usage": {
        "prompt_tokens": 145,
        "completion_tokens": 187,
        "total_tokens": 332
    }
}
```

#### 流式响应

当 `stream: true` 时，响应为 Server-Sent Events 格式：

```
data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1705750500,"model":"deepseek-r1-distill-qwen-7b","choices":[{"index":0,"delta":{"content":"This Tuesday"},"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1705750500,"model":"deepseek-r1-distill-qwen-7b","choices":[{"index":0,"delta":{"content":" 2pm CO2"},"finish_reason":null}]}

...

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1705750500,"model":"deepseek-r1-distill-qwen-7b","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

---

### 4. 模式发现

**POST** `/api/insights/pattern-discovery`

专门用于发现数据中的隐藏模式和非显而易见的关联。

#### 请求体

```json
{
    "data": {
        "hourly_co2": [400, 450, 500, 650, 800, 750, 500, 400],
        "hourly_temperature": [22, 22.5, 23, 23.8, 24.2, 23.9, 23.2, 22.8],
        "occupancy": [5, 10, 15, 25, 30, 25, 10, 5],
        "weather": ["sunny", "sunny", "cloudy", "cloudy", "rainy", "rainy", "clear", "clear"],
        "day_of_week": [1, 1, 1, 1, 1, 1, 1, 1],
        "timestamps": ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00"]
    },
    "timeframe": "daily",
    "pattern_types": ["temporal", "correlational", "behavioral", "anomaly"],
    "minimum_surprise_level": 0.6
}
```

#### 响应

```json
{
    "patterns": [
        {
            "pattern_id": "lunch_rebound_effect",
            "type": "temporal",
            "title": "Post-Lunch CO2 Rebound Phenomenon",
            "description": "CO2 levels show an unexpected secondary peak at 14:00, despite reduced occupancy. This suggests a ventilation system recovery lag combined with metabolic increase from lunch consumption.",
            "surprise_level": 0.82,
            "quality_score": 0.89,
            "novelty_score": 0.95,
            "statistical_significance": 0.91,
            "time_pattern": {
                "occurrence_times": ["13:30-14:30"],
                "frequency": "daily",
                "duration_minutes": 60
            },
            "correlation_strength": 0.76,
            "business_implications": {
                "ventilation_efficiency": "20% reduction during lunch hour",
                "energy_impact": "5-8% HVAC overconsumption",
                "recommended_action": "Adjust ventilation schedule for lunch period"
            }
        },
        {
            "pattern_id": "weather_productivity_inverse",
            "type": "correlational",
            "title": "Inverse Weather-Productivity Correlation",
            "description": "Counter to expectations, rainy weather correlates with improved indoor conditions and reduced CO2 accumulation, suggesting reduced infiltration and better HVAC efficiency.",
            "surprise_level": 0.93,
            "quality_score": 0.87,
            "novelty_score": 0.88,
            "correlation_coefficient": -0.68,
            "mechanisms": [
                "Reduced window opening behavior",
                "Lower outdoor pollution infiltration", 
                "Improved HVAC system efficiency in humid conditions"
            ]
        }
    ],
    "discovery_confidence": 0.85,
    "pattern_novelty_score": 0.91,
    "analysis_metadata": {
        "patterns_evaluated": 25,
        "patterns_above_threshold": 2,
        "analysis_duration_seconds": 2.8,
        "surprise_threshold_used": 0.6
    }
}
```

---

### 5. 模型管理

#### 获取可用模型

**GET** `/models`

```json
{
    "data": [
        {
            "id": "deepseek-r1-distill-qwen-7b",
            "object": "model",
            "created": 1705750000,
            "owned_by": "deepseek",
            "permission": [],
            "root": "deepseek-r1-distill-qwen-7b",
            "parent": null,
            "status": "loaded",
            "size_gb": 4.2,
            "quantization": "Q4_K_M"
        }
    ]
}
```

#### 获取模型信息

**POST** `/api/models/info`

```json
{
    "model_name": "deepseek-r1-distill-qwen-7b"
}
```

响应：
```json
{
    "name": "deepseek-r1-distill-qwen-7b",
    "size": "4.2 GB",
    "quantization": "Q4_K_M",
    "architecture": "Qwen",
    "parameters": "7B",
    "context_length": 8192,
    "capabilities": [
        "text_generation",
        "reasoning",
        "analysis",
        "multilingual"
    ],
    "optimization": {
        "specialized_for": "insight_analysis",
        "training_focus": "australian_buildings",
        "qlora_adapters": []
    }
}
```

---

### 6. 知识库管理

#### 获取知识库统计

**GET** `/knowledge/stats`

```json
{
    "total_documents": 1247,
    "collections": {
        "standards": {
            "document_count": 89,
            "last_updated": "2024-01-20T08:00:00Z"
        },
        "research": {
            "document_count": 456,
            "last_updated": "2024-01-20T08:00:00Z"
        },
        "case_studies": {
            "document_count": 234,
            "last_updated": "2024-01-20T08:00:00Z"
        },
        "surprise_patterns": {
            "document_count": 178,
            "last_updated": "2024-01-20T10:30:00Z"
        },
        "business_intelligence": {
            "document_count": 290,
            "last_updated": "2024-01-20T08:00:00Z"
        }
    },
    "storage_info": {
        "total_size_mb": 1240,
        "index_size_mb": 340,
        "last_optimization": "2024-01-20T06:00:00Z"
    },
    "performance_metrics": {
        "avg_query_time_ms": 45,
        "embedding_dimensions": 1536,
        "similarity_threshold": 0.7
    }
}
```

#### 搜索知识库

**POST** `/knowledge/search`

```json
{
    "query": "Australian building ventilation standards for office buildings",
    "top_k": 5,
    "collection": "standards",
    "similarity_threshold": 0.7
}
```

---

### 7. 洞察质量评估

**POST** `/api/insights/evaluate`

用于评估生成洞察的质量，适合系统优化和验证。

#### 请求体

```json
{
    "insights": [
        {
            "insight": "Tuesday temperatures are consistently higher...",
            "surprise_factor": "high",
            "business_impact": {"energy_waste_aud": 12000},
            "evidence": ["6-week analysis", "HVAC correlation"],
            "recommendations": ["Reschedule cleaning", "Adjust HVAC timing"]
        }
    ],
    "ground_truth": {
        "expected_patterns": ["temperature_anomalies"],
        "known_issues": ["tuesday_cleaning_schedule"]
    }
}
```

#### 响应

```json
{
    "overall_quality_score": 0.87,
    "individual_scores": [
        {
            "insight_index": 0,
            "surprise_factor": 0.85,
            "business_relevance": 0.90,
            "technical_accuracy": 0.88,
            "actionability": 0.85,
            "overall_score": 0.87
        }
    ],
    "quality_metrics": {
        "surprise_factor": 0.85,
        "business_relevance": 0.90,
        "technical_accuracy": 0.88,
        "actionability": 0.85
    },
    "improvement_suggestions": [
        "Add more quantified business impact details",
        "Include additional supporting evidence"
    ]
}
```

---

### 8. 惊喜模式库

**GET** `/api/insights/surprise-library`

获取系统已知的惊喜模式，用于调试和优化。

```json
{
    "total_patterns": 45,
    "categories": {
        "temporal_paradox": [
            {
                "pattern_name": "tuesday_temperature_phenomenon",
                "description": "Tuesday consistently shows higher temperatures...",
                "surprise_factor": "high",
                "reliability": 0.85
            }
        ],
        "correlational_surprise": [
            {
                "pattern_name": "rain_productivity_paradox",
                "description": "Productivity increases on rainy days...",
                "surprise_factor": "very_high",
                "reliability": 0.78
            }
        ]
    }
}
```

---

## 错误处理

### 标准错误响应

```json
{
    "detail": "Error description",
    "error_code": "INSIGHT_GENERATION_FAILED",
    "timestamp": "2024-01-20T10:30:00Z",
    "request_id": "req_123456789"
}
```

### 常见错误码

| 错误码 | HTTP状态 | 说明 |
|--------|----------|------|
| `MODEL_NOT_LOADED` | 503 | 模型未加载或不可用 |
| `INVALID_REQUEST_FORMAT` | 400 | 请求格式错误 |
| `INSIGHT_GENERATION_FAILED` | 500 | 洞察生成失败 |
| `KNOWLEDGE_STORE_UNAVAILABLE` | 503 | 知识库不可用 |
| `RATE_LIMIT_EXCEEDED` | 429 | 请求频率超限 |

## 性能指标

### 响应时间基准

| 端点 | 平均响应时间 | 95%分位数 |
|------|-------------|-----------|
| `/health` | 50ms | 100ms |
| `/api/insights/deep-analysis` | 3.2s | 5.8s |
| `/v1/chat/completions` | 2.1s | 4.2s |
| `/api/insights/pattern-discovery` | 2.8s | 4.5s |
| `/models` | 80ms | 150ms |

### 限制和配额

- **并发请求**: 最多10个并发分析请求
- **请求大小**: 最大10MB
- **生成长度**: 最大4096 tokens
- **超时时间**: 300秒

## SDK 示例

### Python SDK

```python
import requests
from typing import Dict, List, Optional

class DeepSeekIAQClient:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        
    def deep_analysis(self, 
                     current_data: Dict,
                     building_context: Dict,
                     historical_data: Optional[List] = None,
                     surprise_level: str = "balanced") -> Dict:
        """生成深度洞察分析"""
        payload = {
            "current_data": current_data,
            "building_context": building_context,
            "surprise_level": surprise_level
        }
        if historical_data:
            payload["historical_data"] = historical_data
            
        response = requests.post(
            f"{self.base_url}/api/insights/deep-analysis",
            json=payload,
            timeout=300
        )
        response.raise_for_status()
        return response.json()
    
    def chat(self, message: str, system_prompt: Optional[str] = None) -> str:
        """与IAQ专家对话"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": message})
        
        response = requests.post(
            f"{self.base_url}/v1/chat/completions",
            json={
                "model": "deepseek-r1-distill-qwen-7b",
                "messages": messages,
                "temperature": 0.7
            },
            timeout=300
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    
    def discover_patterns(self, data: Dict, 
                         pattern_types: List[str] = None,
                         min_surprise: float = 0.6) -> Dict:
        """发现隐藏模式"""
        payload = {
            "data": data,
            "minimum_surprise_level": min_surprise
        }
        if pattern_types:
            payload["pattern_types"] = pattern_types
            
        response = requests.post(
            f"{self.base_url}/api/insights/pattern-discovery",
            json=payload
        )
        response.raise_for_status()
        return response.json()

# 使用示例
client = DeepSeekIAQClient()

# 深度分析
insights = client.deep_analysis(
    current_data={
        "temperature": [22, 23, 24, 25],
        "co2": [400, 500, 600, 700]
    },
    building_context={
        "building_type": "office",
        "location": "Sydney CBD"
    }
)

# 对话
response = client.chat("Why is my building's CO2 higher on Mondays?")

# 模式发现
patterns = client.discover_patterns({
    "co2": [400, 500, 600, 700, 800],
    "occupancy": [10, 15, 20, 25, 30]
})
```

### JavaScript SDK

```javascript
class DeepSeekIAQClient {
    constructor(baseUrl = 'http://localhost:8001') {
        this.baseUrl = baseUrl;
    }
    
    async deepAnalysis(currentData, buildingContext, options = {}) {
        const payload = {
            current_data: currentData,
            building_context: buildingContext,
            surprise_level: options.surpriseLevel || 'balanced'
        };
        
        if (options.historicalData) {
            payload.historical_data = options.historicalData;
        }
        
        const response = await fetch(`${this.baseUrl}/api/insights/deep-analysis`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            throw new Error(`API Error: ${response.status}`);
        }
        
        return await response.json();
    }
    
    async chat(message, systemPrompt = null) {
        const messages = [];
        if (systemPrompt) {
            messages.push({ role: 'system', content: systemPrompt });
        }
        messages.push({ role: 'user', content: message });
        
        const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                model: 'deepseek-r1-distill-qwen-7b',
                messages: messages,
                temperature: 0.7
            })
        });
        
        const result = await response.json();
        return result.choices[0].message.content;
    }
    
    async discoverPatterns(data, options = {}) {
        const payload = {
            data: data,
            minimum_surprise_level: options.minSurprise || 0.6
        };
        
        if (options.patternTypes) {
            payload.pattern_types = options.patternTypes;
        }
        
        const response = await fetch(`${this.baseUrl}/api/insights/pattern-discovery`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        return await response.json();
    }
}

// 使用示例
const client = new DeepSeekIAQClient();

// 深度分析
const insights = await client.deepAnalysis(
    {
        temperature: [22, 23, 24, 25],
        co2: [400, 500, 600, 700]
    },
    {
        building_type: 'office',
        location: 'Sydney CBD'
    }
);

// 对话
const response = await client.chat("Why is my building's CO2 higher on Mondays?");

// 模式发现
const patterns = await client.discoverPatterns({
    co2: [400, 500, 600, 700, 800],
    occupancy: [10, 15, 20, 25, 30]
});
```

## 最佳实践

### 1. 数据质量

- 确保时间戳格式一致
- 提供足够的数据点（建议最少5个）
- 包含相关的建筑上下文信息
- 验证数据范围的合理性

### 2. 性能优化

- 对于大量数据，考虑分批处理
- 使用历史数据时，限制在最近相关的时间段
- 合理设置`surprise_level`以平衡质量和性能

### 3. 错误处理

- 始终检查HTTP状态码
- 处理超时情况（特别是深度分析）
- 实现重试机制（建议指数退避）

### 4. 安全考虑

- 不要在请求中包含敏感个人信息
- 验证输入数据格式和范围
- 监控API使用量避免滥用