# LLM智能数据分析模块

> 🚀 **产品级LLM集成方案** - 与前后端完全兼容的渐进式智能化升级
> 基于 DeepSeek R1 + RAG + 向量化存储，提供CSV数据的智能对话分析

## 🎯 产品定位

**智能建筑数据分析助手** - 用户上传CSV文件，通过自然语言对话获得专业分析、可视化图表和预测洞察。

### 核心产品价值
- **即时上传**: 拖拽CSV文件 → 5秒内可对话
- **智能问答**: 自然语言 → 专业分析 + 可视化  
- **记忆对话**: 上下文理解 + 多轮深入
- **预测洞察**: 历史数据 → 未来趋势预测

## 🏗️ 系统架构设计

### 完全兼容的渐进式集成

```
用户上传CSV → 前端解析 → 后端存储 → LLM向量化 → 智能对话分析
             ↓
现有系统(经典模式) ←→ 模式切换 ←→ LLM增强模式(新功能)
             ↓
        完全向后兼容 + 零风险集成
```

### 🔄 双模式设计

#### 经典模式 (现有系统)
- 保持原有的问答流程完全不变
- 意图分类 → RAG检索 → SQL查询 → GPT回答
- 性能和功能与当前完全一致

#### AI增强模式 (新LLM功能)  
- 智能数据检索和向量化分析
- 可视化图表自动生成
- 时间序列预测建模
- 多轮对话记忆管理

## 🛠️ 技术架构详细设计

### 数据存储方案

#### 混合存储架构
```python
数据存储层 = {
    "系统历史数据": {
        "存储": "PostgreSQL (ETL模块)",
        "内容": "C27建筑历史数据、学术日历、天气", 
        "用途": "知识库、基准对比、模式学习"
    },
    "用户上传数据": {
        "存储": "PostgreSQL (Backend模块)",
        "内容": "用户CSV文件 → IAQFact/IAQWide表",
        "用途": "个人数据分析、定制化洞察"
    },
    "向量知识层": {
        "存储": "ChromaDB", 
        "内容": "数据模式向量 + RAG知识库",
        "用途": "智能检索、模式匹配、洞察生成"
    }
}
```

#### CSV数据向量化策略
- **时间窗口分块**: 每24小时数据为一个chunk
- **列组合分块**: 相关指标组合(如温度+湿度+CO2)
- **统计摘要分块**: 每个时间段的统计特征  
- **异常事件分块**: 检测到的异常数据段
- **趋势模式分块**: 上升/下降/波动趋势段

### 对话记忆与会话管理

```python
会话状态管理 = {
    "短期记忆": {
        "存储": "Redis",
        "内容": "当前会话上下文、已分析数据、中间结果",
        "TTL": "2小时"
    },
    "长期记忆": {
        "存储": "PostgreSQL", 
        "内容": "用户偏好、常用分析模式、历史洞察",
        "索引": "用户ID + 时间戳"
    },
    "文件关联记忆": {
        "存储": "文件ID与对话历史的关联",
        "功能": "跨文件对比分析、引用历史结果"
    }
}
```

### 可视化与预测模块

#### 智能图表生成
```python
可视化系统 = {
    "图表类型": ["时间序列图", "相关性热图", "分布图", "异常检测图"],
    "智能选择": "基于数据类型和问题自动选择最佳图表",
    "交互式": "生成可交互的HTML图表",
    "代码生成": "为用户生成可复现的Python分析代码"
}
```

#### 轻量级预测引擎  
```python
预测模型 = {
    "ARIMA": "时间序列预测",
    "Prophet": "带季节性的趋势预测",
    "Linear Regression": "简单趋势拟合", 
    "Exponential Smoothing": "平滑预测",
    "智能选择": "根据数据特征自动选择最优模型"
}
```

## 🔌 与前后端完整对接方案

### 前端集成 (React)

#### 模式切换UI设计
```javascript
// AskQuestion.jsx - 添加模式选择器
const AnalysisMode = {
  CLASSIC: 'classic',     // 现有模式保持不变
  ENHANCED: 'enhanced'    // 新LLM增强模式
}

// 界面设计 - 渐进式增强
<div className="mode-selector">
  {/* 保持现有的useApi开关 */}
  <label>
    <input type="checkbox" checked={useApi} />
    Using API data
  </label>
  
  {/* 新增：AI分析模式选择 */}
  {useApi && systemFeatures.llm_service_enabled && (
    <div className="ai-enhancement">
      <span className="beta-badge">🚀 Beta</span>
      <select value={analysisMode} onChange={setAnalysisMode}>
        <option value="classic">Classic Mode</option>
        <option value="enhanced">AI Enhanced Mode</option>
      </select>
    </div>
  )}
</div>
```

### 后端集成 (FastAPI)

#### 完全向后兼容的API扩展
```python
# app/api/routes/question.py - 零风险扩展

class QuestionRequest(BaseModel):
    question: str = Field(..., description="用户要提问的问题")
    # 新增字段，默认值保证向后兼容
    analysis_mode: str = Field(default="classic", description="分析模式")
    session_id: str | None = Field(default=None, description="会话ID")

@router.post("/ask")
async def ask_question(request: QuestionRequest, ...):
    if request.analysis_mode == "enhanced":
        # 🚀 新的LLM增强模式
        return await handle_enhanced_mode(request, current_user, db)
    else:
        # 📌 保持原有的经典模式完全不变
        return await handle_classic_mode(request, current_user, db)

async def handle_classic_mode(request, current_user, db):
    """经典模式 - 原有逻辑完全不动"""
    # 🔒 现有代码保持100%不变
    normalized_question = normalize_metrics_with_llm(request.question)
    intent = classify_intent(normalized_question)
    # ... 其他现有逻辑保持不变
    
async def handle_enhanced_mode(request, current_user, db):
    """增强模式 - 调用新LLM服务"""
    llm_response = await call_llm_service({
        "question": request.question,
        "user_id": str(current_user.id),
        "session_id": request.session_id
    })
    
    return QuestionResponse(
        answer=llm_response["answer"],
        visualizations=llm_response.get("visualizations", []),  # 新增
        predictions=llm_response.get("predictions", {}),        # 新增
        session_id=llm_response.get("session_id")               # 新增
    )
```

#### 智能降级机制
```python
# 自动降级保证系统稳定性
class LLMClient:
    async def call_llm_service(self, request_data: Dict) -> Optional[Dict]:
        try:
            response = await self.client.post(f"{self.base_url}/analyze", json=request_data)
            return response.json()
        except Exception as e:
            logger.warning(f"LLM服务不可用，自动降级到经典模式: {e}")
            return None  # 自动降级到经典模式
```

### LLM服务架构

#### 独立微服务部署
```docker
# docker-compose.yml - 添加LLM服务，不影响现有服务
services:
  # 现有服务保持不变
  backend: # ... 现有配置不动
  frontend: # ... 现有配置不动
    
  # 🆕 新增LLM服务 - 完全独立
  llm-service:
    build: ./LLM
    ports: ["8001:8001"]  # 独立端口
    environment:
      - DATABASE_URL=postgresql://postgres:changethis@db:5432/app
    depends_on: [backend, chromadb]
    profiles: ["llm"]  # 可选启动
  
  # 🆕 向量数据库 - 独立服务
  chromadb:
    image: chromadb/chroma:latest
    ports: ["8002:8000"]
    profiles: ["llm"]
```

## 🚀 渐进式部署路径

### 阶段0: 零风险准备 (无任何影响)
```bash
# 1. 代码准备 - 不部署
git checkout -b feature/llm-integration
# 添加LLM代码，但功能开关默认关闭

# 2. 环境准备 - 可选启动  
docker-compose --profile llm up -d  # 只启动LLM相关服务
```

### 阶段1: 内部测试 (生产零影响)
```bash
# 开启LLM服务（仅测试环境）
ENABLE_LLM_SERVICE=true  # 仅测试环境
# 超级用户可见新功能，普通用户看不到
```

### 阶段2: 灰度发布 (用户可选)
```bash
# 生产环境启用，但默认关闭
ENABLE_LLM_SERVICE=true
LLM_DEFAULT_MODE=classic  # 默认仍是经典模式
# 用户主动选择是否使用新功能
```

### 阶段3: 全面启用 (完全兼容)
```bash
# 默认推荐新模式，但仍可切换
LLM_DEFAULT_MODE=enhanced  # 默认改为增强模式
# 保持向后兼容，随时可以切换回经典模式
```

## ⚙️ 配置管理与功能开关

### 环境变量配置
```bash
# .env - 新增LLM相关配置，不影响现有配置

# 🆕 LLM功能开关
ENABLE_LLM_SERVICE=false          # 默认关闭，确保向后兼容
LLM_SERVICE_URL=http://localhost:8001
LLM_DEFAULT_MODE=classic          # 默认经典模式
LLM_AUTO_FALLBACK=true            # 自动降级开关

# 🆕 功能特性开关
ENABLE_VISUALIZATIONS=false      # 可视化功能
ENABLE_PREDICTIONS=false          # 预测功能  
ENABLE_CONVERSATION_MEMORY=false  # 对话记忆
```

### 一键回滚方案
```bash
# 紧急回滚 - 30秒内完成
echo "ENABLE_LLM_SERVICE=false" >> .env
docker-compose restart backend

# 或者停止LLM服务
docker-compose --profile llm down
```

## 🛡️ 完全兼容保证

### ✅ 零影响承诺
- **API兼容**: 所有现有API调用方式完全不变
- **数据兼容**: 现有数据库结构零改动
- **功能兼容**: 现有功能行为完全一致  
- **性能兼容**: 不启用LLM时性能无任何影响

### 🔄 风险控制机制
- **功能开关**: 一键关闭所有新功能
- **自动降级**: LLM故障时自动回退
- **独立部署**: LLM服务故障不影响主服务
- **实时监控**: 健康检查和性能监控

## 📱 完整用户体验流程

### Step 1: 文件上传体验
```javascript
用户操作流程 = {
  1: "用户拖拽CSV → UploadData.jsx",
  2: "Web Worker解析 → 前端预览", 
  3: "POST /api/v1/data/upload/sensor-data",
  4: "后端存储到PostgreSQL → 返回file_id",
  5: "前端保存file_id到UserContext"
}

LLM增强 = {
  "上传后": "LLM自动分析数据特征 → 生成数据摘要",
  "向量化": "数据切片向量化存储到ChromaDB", 
  "智能提示": "根据数据内容生成推荐问题"
}
```

### Step 2: 智能对话体验
```javascript
对话流程 = {
  1: "用户输入问题 → AskQuestion.jsx",
  2: "POST /api/v1/question/ask (带file_id)",
  3: "后端question.py → LLM服务调用", 
  4: "LLM分析 → 生成回答 + 可视化",
  5: "前端实时显示 → 对话历史保存"
}

LLM核心能力 = {
  "数据检索": "根据问题智能检索相关数据",
  "分析生成": "统计分析 + 可视化图表",
  "预测建模": "时间序列预测",
  "对话记忆": "多轮上下文理解"
}
```

## 🎯 最终产品体验

### 用户使用场景
1. **用户登录** → 上传建筑传感器CSV文件
   - ✅ 5秒内完成解析和向量化
   - ✅ 自动生成数据摘要和推荐问题

2. **开始对话** → "分析一下这个月的CO2趋势"
   - ✅ 智能检索相关时间段数据
   - ✅ 生成趋势图 + 专业分析
   - ✅ 提供改善建议

3. **深入问答** → "能预测下周的空气质量吗？"
   - ✅ 基于历史数据训练预测模型
   - ✅ 生成预测曲线 + 置信区间
   - ✅ 结合天气等外部因素

4. **持续对话** → 多轮深入分析
   - ✅ 记住前面的分析结果
   - ✅ 关联不同问题的答案
   - ✅ 逐步深入洞察

## 🏆 技术优势

- **即插即用**: 完美集成现有前后端架构
- **渐进增强**: 不破坏现有功能，逐步添加智能能力
- **数据安全**: 用户数据隔离，支持多租户
- **可扩展性**: 微服务架构，便于功能扩展
- **零风险**: 完全向后兼容，一键回滚

## 📊 数据资源优势

### ETL模块集成
- **丰富历史数据**: C27建筑完整IAQ数据
- **多维度分析**: 时间、空间、环境、学术、天气
- **质量保证**: 经过专业ETL处理的清洗数据
- **对比基准**: 用户数据 vs UNSW标准建筑表现

---

## 🚀 快速开始

### 快速部署 (渐进式)

#### 方式1: 仅启动LLM服务 (测试)
```bash
# 启动LLM相关服务，不影响现有系统
cd project-root
docker-compose --profile llm up -d

# 验证LLM服务
curl http://localhost:8001/health
```

#### 方式2: 完整集成部署
```bash
# 1. 更新后端代码 (添加LLM集成)
git checkout feature/llm-integration

# 2. 启动所有服务 (包括LLM)
docker-compose --profile llm up -d

# 3. 配置功能开关
echo "ENABLE_LLM_SERVICE=true" >> .env
echo "LLM_DEFAULT_MODE=classic" >> .env

# 4. 重启后端使配置生效
docker-compose restart backend
```

#### 方式3: 一键体验 (开发环境)
```bash
# 快速启动完整演示环境
cd LLM
chmod +x scripts/setup_complete_system.sh
./scripts/setup_complete_system.sh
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