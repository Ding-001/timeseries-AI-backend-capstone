# DeepSeek IAQ Insight Analyzer

> 基于 DeepSeek R1 + QLoRA + RAG 的智能室内空气质量洞察分析系统
> 专为澳洲建筑环境优化，提供出乎意料但可信的深度分析

## 系统概述

本系统结合了先进的大语言模型、检索增强生成(RAG)技术和量化低秩适应(QLoRA)微调，专门设计用于分析建筑物室内空气质量(IAQ)数据，并生成有趣的、有洞察力的分析报告。

### 核心特性

- **🧠 DeepSeek R1 模型**: 7B参数的高性能语言模型，支持CPU和Apple Silicon
- **🔍 Interesting Insights Engine**: 专门设计的洞察引擎，发现意外但可信的数据模式
- **📚 RAG 知识增强**: 整合澳洲建筑标准、IAQ研究和最佳实践
- **⚡ QLoRA 微调**: 针对澳洲建筑环境的专门训练
- **🌐 OpenAI API 兼容**: 标准化的API接口，便于集成
- **🐳 Docker 部署**: 一键部署，支持多环境

## 快速开始

### 系统要求

**最低配置**:
- 内存: 8GB RAM (推荐 16GB+)
- 存储: 20GB 可用空间
- Docker & Docker Compose
- Python 3.8+

**推荐配置**:
- 内存: 16GB+ RAM
- 存储: 50GB+ SSD
- NVIDIA GPU (可选，用于加速训练)

### 一键部署

```bash
# 1. 进入LLM目录
cd LLM

# 2. 运行一键部署脚本
chmod +x scripts/setup_complete_system.sh
./scripts/setup_complete_system.sh

# 3. 等待部署完成（首次可能需要10-20分钟）
```

### 手动部署

如果需要逐步部署：

```bash
# 1. 复制环境配置
cp .env.example .env

# 2. 启动基础服务
docker-compose up -d ollama chromadb

# 3. 下载模型
docker exec deepseek-ollama ollama pull deepseek-r1-distill-qwen-7b

# 4. 安装依赖并初始化知识库
pip install -r requirements.txt
python -m rag.tools.knowledge_ingestion

# 5. 生成训练数据（可选）
python training/generate_insight_data.py --samples 2000 --australian-focus

# 6. 启动主服务
docker-compose up -d deepseek-api
```

## 服务地址

部署完成后，系统提供以下服务：

- **主API服务**: http://localhost:8001
- **API文档**: http://localhost:8001/docs
- **健康检查**: http://localhost:8001/health
- **ChromaDB**: http://localhost:8002

## API 使用指南

### 1. 深度洞察分析

**端点**: `POST /api/insights/deep-analysis`

```python
import requests

# 示例请求
response = requests.post("http://localhost:8001/api/insights/deep-analysis", json={
    "current_data": {
        "temperature": [22.5, 23.1, 23.8, 24.2, 24.1],
        "co2": [450, 520, 680, 750, 820],
        "humidity": [45, 47, 49, 52, 50],
        "occupancy": [12, 18, 25, 28, 24],
        "timestamps": ["09:00", "10:00", "11:00", "12:00", "13:00"]
    },
    "building_context": {
        "building_type": "office tower",
        "location": "Sydney CBD", 
        "floor_area": "25000 m²",
        "occupancy": "850 people",
        "hvac_system": "VAV with central plant"
    },
    "insight_focus": "patterns",
    "surprise_level": "balanced"
})

insights = response.json()
```

**响应示例**:
```json
{
    "insights": [
        {
            "type": "temporal_paradox",
            "title": "The Tuesday Temperature Phenomenon",
            "insight": "Surprisingly, Tuesday consistently shows 0.8°C higher temperatures despite identical occupancy patterns...",
            "surprise_factor": "high",
            "confidence_score": 0.85,
            "business_impact": {
                "energy_waste_aud": 12000,
                "productivity_loss_aud": 8500
            },
            "evidence": [
                "6-week temperature data analysis",
                "HVAC schedule correlation study"
            ],
            "recommendations": [
                "Investigate Tuesday-specific HVAC scheduling",
                "Review cleaning schedule impact on thermal mass"
            ]
        }
    ],
    "surprise_score": 0.78,
    "generation_metadata": {
        "generation_time_seconds": 3.2,
        "insights_generated": 4
    }
}
```

### 2. OpenAI 兼容聊天接口

**端点**: `POST /v1/chat/completions`

```python
import openai

# 配置客户端
client = openai.OpenAI(
    base_url="http://localhost:8001/v1",
    api_key="not-required"
)

# 发送请求
response = client.chat.completions.create(
    model="deepseek-r1-distill-qwen-7b",
    messages=[
        {"role": "system", "content": "You are an expert building performance analyst."},
        {"role": "user", "content": "Analyze this CO2 pattern: 400ppm at 9am, 800ppm at 12pm, 450ppm at 6pm"}
    ],
    temperature=0.3,
    max_tokens=1024
)

print(response.choices[0].message.content)
```

### 3. 模式发现

**端点**: `POST /api/insights/pattern-discovery`

```python
# 发现隐藏模式
response = requests.post("http://localhost:8001/api/insights/pattern-discovery", json={
    "data": {
        "hourly_co2": [400, 450, 500, 650, 800, 750, 500, 400],
        "occupancy": [5, 10, 15, 25, 30, 25, 10, 5],
        "weather": ["sunny", "sunny", "cloudy", "cloudy", "rainy", "rainy", "clear", "clear"]
    },
    "timeframe": "daily",
    "pattern_types": ["temporal", "correlational", "behavioral"],
    "minimum_surprise_level": 0.6
})

patterns = response.json()
```

### 4. 获取模型信息

```python
# 检查可用模型
models = requests.get("http://localhost:8001/models").json()

# 检查系统健康状态
health = requests.get("http://localhost:8001/health").json()

# 获取知识库统计
knowledge_stats = requests.get("http://localhost:8001/knowledge/stats").json()
```

## QLoRA 微调

### 生成训练数据

```bash
# 生成2000个澳洲建筑环境专用样本
python training/generate_insight_data.py --samples 2000 --australian-focus

# 查看生成的训练数据
head training/datasets/insight_training_data.jsonl
```

### 开始训练

```bash
# 启动训练环境
docker-compose --profile training run deepseek-training

# 或者使用训练脚本
python training/train_qlora.py --config training/configs/insight_config.yaml
```

### 自定义训练数据

1. 替换训练数据文件: `training/datasets/insight_training_data.jsonl`
2. 格式要求：
```json
{"messages": [
    {"role": "system", "content": "You are an IAQ insight analyst..."},
    {"role": "user", "content": "Analyze this building data..."},
    {"role": "assistant", "content": "I notice an interesting pattern..."}
]}
```

## 管理命令

### 服务管理

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f deepseek-api

# 重启服务
docker-compose restart

# 停止所有服务
docker-compose down

# 完全重建
docker-compose down -v && docker-compose up -d --build
```

### 模型管理

```bash
# 列出已安装模型
docker exec deepseek-ollama ollama list

# 删除模型（释放空间）
docker exec deepseek-ollama ollama rm deepseek-r1-distill-qwen-7b

# 重新拉取模型
docker exec deepseek-ollama ollama pull deepseek-r1-distill-qwen-7b
```

### 知识库管理

```bash
# 重新初始化知识库
python -m rag.tools.knowledge_ingestion --rebuild

# 添加自定义知识
python -m rag.tools.add_custom_knowledge --file your_knowledge.txt

# 查看知识库统计
python -m rag.tools.knowledge_stats
```

## 配置选项

### 环境变量 (.env)

```bash
# 模型配置
MODEL_NAME=deepseek-r1-distill-qwen-7b
QUANTIZATION=Q4_K_M
MAX_TOKENS=8192
TEMPERATURE=0.7

# 服务配置
API_PORT=8001
CHROMADB_PORT=8002
REQUEST_TIMEOUT=300

# RAG配置
RAG_ENABLED=true
KNOWLEDGE_TOP_K=5
CHUNK_SIZE=1000

# 洞察引擎配置
SURPRISE_THRESHOLD=0.6
BUSINESS_FOCUS=true
AUSTRALIAN_CONTEXT=true
```

## 性能优化

### GPU 加速

如果有NVIDIA GPU：

```bash
# 检查GPU支持
nvidia-smi

# 启用GPU模式
echo "QUANTIZATION=Q5_K_M" >> .env
docker-compose restart
```

### 内存优化

```bash
# 降低量化级别（减少内存使用）
echo "QUANTIZATION=Q2_K" >> .env

# 减少上下文长度
echo "MAX_TOKENS=4096" >> .env

docker-compose restart
```

## 故障排除

### 常见问题

**1. 模型下载失败**
```bash
# 检查网络连接
curl -I https://ollama.ai

# 手动下载
docker exec -it deepseek-ollama ollama pull deepseek-r1-distill-qwen-7b
```

**2. 内存不足**
```bash
# 监控内存使用
docker stats

# 降低量化级别
echo "QUANTIZATION=Q2_K" >> .env
docker-compose restart
```

**3. API 响应慢**
```bash
# 检查模型状态
curl http://localhost:8001/health

# 预热模型
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-r1-distill-qwen-7b","messages":[{"role":"user","content":"Hello"}]}'
```

**4. 知识库错误**
```bash
# 重建知识库
docker-compose exec deepseek-api python -m rag.tools.knowledge_ingestion --rebuild

# 检查ChromaDB连接
curl http://localhost:8002/api/v1/heartbeat
```

### 日志分析

```bash
# API服务日志
docker-compose logs deepseek-api

# Ollama服务日志
docker-compose logs ollama

# ChromaDB日志
docker-compose logs chromadb

# 详细调试模式
docker-compose logs -f deepseek-api | grep ERROR
```

## 集成示例

### Python集成

```python
from typing import Dict, List
import requests

class IAQInsightClient:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
    
    def analyze_building_data(self, sensor_data: Dict, building_info: Dict) -> Dict:
        """分析建筑数据并获得洞察"""
        response = requests.post(
            f"{self.base_url}/api/insights/deep-analysis",
            json={
                "current_data": sensor_data,
                "building_context": building_info,
                "surprise_level": "balanced"
            }
        )
        return response.json()
    
    def chat_with_expert(self, message: str) -> str:
        """与IAQ专家聊天"""
        response = requests.post(
            f"{self.base_url}/v1/chat/completions",
            json={
                "model": "deepseek-r1-distill-qwen-7b",
                "messages": [
                    {"role": "system", "content": "You are an IAQ expert."},
                    {"role": "user", "content": message}
                ]
            }
        )
        return response.json()["choices"][0]["message"]["content"]

# 使用示例
client = IAQInsightClient()
insights = client.analyze_building_data(
    sensor_data={"temperature": [22, 23, 24], "co2": [400, 500, 600]},
    building_info={"type": "office", "location": "Sydney"}
)
```

### JavaScript集成

```javascript
class IAQInsightClient {
    constructor(baseUrl = 'http://localhost:8001') {
        this.baseUrl = baseUrl;
    }
    
    async analyzeBuildingData(sensorData, buildingInfo) {
        const response = await fetch(`${this.baseUrl}/api/insights/deep-analysis`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                current_data: sensorData,
                building_context: buildingInfo,
                surprise_level: 'balanced'
            })
        });
        return await response.json();
    }
    
    async chatWithExpert(message) {
        const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                model: 'deepseek-r1-distill-qwen-7b',
                messages: [
                    {role: 'system', content: 'You are an IAQ expert.'},
                    {role: 'user', content: message}
                ]
            })
        });
        const result = await response.json();
        return result.choices[0].message.content;
    }
}

// 使用示例
const client = new IAQInsightClient();
const insights = await client.analyzeBuildingData(
    {temperature: [22, 23, 24], co2: [400, 500, 600]},
    {type: 'office', location: 'Sydney'}
);
```

## 许可证

本项目仅用于教育和研究目的。

## 技术支持

如需帮助，请：
1. 查看本文档的故障排除部分
2. 检查 Docker 日志: `docker-compose logs`
3. 确保系统满足最低要求
4. 验证网络连接和端口可用性