# IAQ LLM - 室内空气质量专用语言模型

## 🎯 项目概述
为IAQ（室内空气质量）数据分析构建专用LLM，通过QLoRA微调实现低成本高效训练，并提供OpenAI兼容API供团队成员远程调用。

**核心特点**：
- 完全兼容OpenAI API，无需修改业务逻辑
- 本地部署，零API成本
- 针对IAQ数据优化，回答更准确
- 支持公网访问，团队协作便捷

---

## 🚀 快速开始（给部署者）

### 1. 环境准备（完成✅）
```bash
# 已配置conda环境: iaq_llm
conda activate iaq_llm
```

### 2. 模型训练（已完成✅）
- ✅ 数据准备：1641个IAQ问答对
- ✅ 模型训练：GPT-Neo 1.3B + QLoRA微调
- ✅ 训练时间：3.3分钟（1个epoch）
- ✅ Loss降低：2.04 → 0.09

### 3. 一键启动服务
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM
./start_server.sh
```
服务将在 `http://localhost:8090` 启动

### 4. 手动启动（备选）
```bash
cd serve
source /home/jeffery/anaconda3/bin/activate iaq_llm
python server.py
```

### 5. 公网访问（推荐）✨

#### 一键启动公网服务（已配置✅）
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM
./start_public_server.sh
```

启动后会显示类似输出：
```
🌐 启动Cloudflare隧道...
+--------------------------------------------------------------------------------------------+
|  Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):  |
|  https://abc-def-ghi.trycloudflare.com                                                    |
+--------------------------------------------------------------------------------------------+
```

**团队成员使用地址**：`https://kitchen-eur-nodes-thomson.trycloudflare.com/v1`

⚠️ **重要提醒**：Cloudflare隧道地址每次重启都会变化！使用前请联系部署者获取最新地址。

#### 优势
- ✅ **完全免费**：无时间/流量限制
- ✅ **全球加速**：Cloudflare CDN
- ✅ **HTTPS安全**：自带SSL证书
- ✅ **即开即用**：无需注册账户

---

## 👥 给伙伴的集成指南

### 方式1：修改环境变量（推荐）

在 `docker-compose.yml` 中找到backend服务，修改环境变量：

```yaml
backend:
  environment:
    # 原来的OpenAI配置
    # - OPENAI_API_KEY=${OPENAI_API_KEY:-}
    
    # 改为我们的服务
    - OPENAI_API_KEY=any-key-you-want  # 随便填
    - OPENAI_BASE_URL=https://kitchen-eur-nodes-thomson.trycloudflare.com/v1  # ⚠️ 联系部署者获取最新地址
```

⚠️ **注意**：隧道地址会变化，需要联系部署者获取当前地址并更新此处。

### 方式2：修改代码

找到所有使用OpenAI的Python文件，修改初始化代码：

```python
# 原代码
from openai import OpenAI
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# 改为
from openai import OpenAI
openai_client = OpenAI(
    api_key="any-key",  # 随意填写
    base_url=os.getenv("OPENAI_BASE_URL", "https://kitchen-eur-nodes-thomson.trycloudflare.com/v1")
)
```

### 方式3：全局替换（最简单）

创建一个新的配置文件 `/Backend/backend/app/chat_core/openai_client.py`：

```python
import os
from openai import OpenAI

# 使用我们的LLM服务
openai_client = OpenAI(
    api_key="any-key",
    base_url="https://kitchen-eur-nodes-thomson.trycloudflare.com/v1"  # ⚠️ 联系部署者获取最新地址
)
```

其他文件无需修改，因为都是从这里导入 `openai_client`。

### 方式4：运行集成示例（推荐学习）

运行完整的集成示例来了解具体修改步骤：

```bash
cd examples
python integration_example.py
```

这个脚本会：
- 演示3种集成方式
- 模拟现有后端的调用逻辑
- 提供详细的修改指南
- 测试API连接和功能

### 测试连接

```bash
# 测试API是否可用（⚠️ 联系部署者获取最新地址）
curl https://kitchen-eur-nodes-thomson.trycloudflare.com/v1/models

# Python测试
python -c "
from openai import OpenAI
client = OpenAI(api_key='test', base_url='https://kitchen-eur-nodes-thomson.trycloudflare.com/v1')
response = client.chat.completions.create(
    model='iaq-model',
    messages=[{'role': 'user', 'content': 'Hello'}]
)
print(response.choices[0].message.content)
"
```

📞 **获取最新地址**：每次服务重启后，隧道地址都会变化。请联系部署者获取当前可用地址。

---

## 📊 技术架构

### 核心数据
- 数据源：`/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv`
- 数据规模：17万行，8.5MB
- 数据内容：9个房间、84天、30分钟间隔的IAQ数据（CO2、温度、湿度、占用率）

### 技术栈
- **基础模型**：GPT-Neo 1.3B（EleutherAI，兼容torch 1.12）
- **微调技术**：QLoRA（兼容老版本transformers）
- **API框架**：FastAPI + OpenAI兼容接口
- **网络穿透**：ngrok/Cloudflare Tunnel

### 训练配置（已完成）
- LoRA参数：r=64, alpha=128, dropout=0.05
- 目标模块：["c_attn", "c_proj"]（GPT-Neo架构）
- 批次大小：4（梯度累积2步）
- 学习率：5e-4
- 训练轮数：1个epoch
- 训练样本：1476个，验证样本：165个

### 性能指标（实测）
- 推理速度：~1 tokens/s (训练环境)
- 训练时间：3.3分钟
- 显存使用：约8GB peak
- 模型大小：2.8GB（pytorch_model.bin）

---

## 📁 目录结构

```
LLM/
├── README.md               # 本文档
├── requirements.txt        # Python依赖
├── train/                  # 训练相关
│   ├── prepare_data.py    # CSV转问答对
│   ├── train_compatible.py # 训练脚本
│   ├── iaq_dataset*.jsonl # 生成的数据集
│   ├── gpt-neo-1.3B/      # 基础模型
│   └── iaq_gptneo_model/  # 训练后的模型
├── serve/                  # API服务
│   ├── server.py          # FastAPI服务器（OpenAI兼容）
│   └── server.log         # 运行日志
├── examples/               # 集成示例
│   └── integration_example.py # 后端集成指南
├── start_server.sh         # 本地启动脚本
├── start_public_server.sh  # 公网启动脚本
├── cleanup.sh              # 清理脚本
└── test_api.py            # API测试脚本
```

---

## 🧪 数据集设计

### 自动生成的问答类型

1. **单点查询**
   - Q: "What is the CO2 in room K-C27-106 at 2025-01-04 13:00?"
   - A: "The CO2 in room K-C27-106 at 2025-01-04 13:00 is 409.0."

2. **统计分析**
   - Q: "What is the average temperature in room K-C27-107?"
   - A: "The average temperature in room K-C27-107 is 22.6°C."

3. **比较分析**
   - Q: "Compare the humidity between K-C27-106 and K-C27-108"
   - A: "Room K-C27-106 has an average humidity of 68.5%, which is higher than room K-C27-108's 67.4%."

4. **趋势分析**
   - Q: "What is the trend of CO2 in room K-C27-109?"
   - A: "The CO2 in room K-C27-109 shows a decreasing trend, from 425.0 to 409.5."

5. **异常检测**
   - Q: "Are there any abnormal temperature readings?"
   - A: "Yes, abnormal temperature readings detected. Room K-C27-101 had 28.5°C, exceeding the normal threshold of 26°C."

6. **舒适度评估**
   - Q: "Is room K-C27-110 comfortable?"
   - A: "Room K-C27-110 comfort analysis: Temperature is comfortable (22.8°C), Humidity is comfortable (55%), CO2 is comfortable (410)."

---

## 🛠️ API使用示例

### 基础对话
```python
from openai import OpenAI

client = OpenAI(
    api_key="test",
    base_url="https://kitchen-eur-nodes-thomson.trycloudflare.com/v1"
)

response = client.chat.completions.create(
    model="iaq-model",
    messages=[
        {"role": "user", "content": "分析K-C27-106房间的空气质量"}
    ]
)
print(response.choices[0].message.content)
```

### 流式输出
```python
stream = client.chat.completions.create(
    model="iaq-model",
    messages=[{"role": "user", "content": "详细分析所有房间的数据"}],
    stream=True
)

for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### 多轮对话
```python
messages = [
    {"role": "user", "content": "哪些房间的CO2超标？"}
]

response = client.chat.completions.create(model="iaq-model", messages=messages)
messages.append(response.choices[0].message.model_dump())
messages.append({"role": "user", "content": "这些房间的温度如何？"})

response = client.chat.completions.create(model="iaq-model", messages=messages)
print(response.choices[0].message.content)
```

---

## ⚙️ 系统要求

- **GPU**：8GB+ 显存（RTX 3060以上）
- **内存**：16GB RAM
- **存储**：20GB可用空间
- **Python**：3.8+
- **CUDA**：11.8+
- **网络**：稳定上传带宽 >5Mbps（用于公网访问）

---

## 🔧 运维管理

### 查看日志
```bash
# API日志
tail -f serve/api.log

# 训练日志
ls train/logs/
```

### 停止服务
```bash
cd scripts
./stop.sh
```

### 重启服务
```bash
./stop.sh
./deploy.sh
```

### 监控状态
```bash
# 检查API健康
curl http://localhost:8090/health

# 查看GPU使用
nvidia-smi

# 查看进程
ps aux | grep -E "server.py|ngrok"
```

---

## ❓ 常见问题

### 1. CUDA内存不足
```python
# 在 train/train_qlora.py 中修改
per_device_train_batch_size=2  # 减小批次
gradient_accumulation_steps=8  # 增加梯度累积
```

### 2. 隧道地址失效
- **Cloudflare隧道地址会变化**：每次服务重启都生成新地址
- **解决方案**：联系部署者获取最新地址，或使用付费固定域名服务
- **实时获取地址**：查看部署者的终端输出或询问当前可用地址

### 3. API响应慢
```bash
# 检查是否使用GPU
nvidia-smi  # 应该看到python进程

# 检查模型加载
curl http://localhost:8090/health
```

### 4. 伙伴无法连接
- **首先确认地址**：联系部署者确认当前隧道地址是否正确
- 确认隧道正在运行：`ps aux | grep cloudflared`
- 确认本地API正常：`curl http://localhost:8090/health`
- 测试隧道连接：`curl https://你的隧道地址/health`

### 5. 想使用不同的模型
```python
# 在 train/train_qlora.py 中修改
model_name = "meta-llama/Llama-3.2-8B-Instruct"  # 或其他模型
```

---

## 📈 性能优化建议

1. **使用缓存**：对常见问题缓存响应
2. **批处理**：同时处理多个请求
3. **模型量化**：使用GPTQ或AWQ进一步压缩
4. **负载均衡**：部署多个实例
5. **CDN加速**：使用Cloudflare CDN

---

## 🔄 更新记录

- 2025-01-07：初始版本，支持QLoRA微调和OpenAI兼容API
- 数据集：C27_optimal_9rooms_84days_30min.csv
- 模型：Qwen2.5-7B-Instruct
- 接口：完全兼容OpenAI Chat Completions API v1

---

## 📞 支持

遇到问题时的排查步骤：
1. 查看API日志：`cat serve/api.log`
2. 检查GPU状态：`nvidia-smi`
3. 验证网络连接：`curl http://localhost:8090/health`
4. 查看本文档的常见问题部分

伙伴只需要修改API地址，其他代码完全不用改