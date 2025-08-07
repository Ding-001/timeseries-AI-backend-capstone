#!/bin/bash
"""
LLM项目清理脚本
删除开发过程中的临时文件，保留核心文件
预计释放约28GB空间
"""

set -e

echo "🧹 LLM项目清理"
echo "================"

cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM

# 计算清理前大小
BEFORE_SIZE=$(du -sh train/ | cut -f1)
echo "清理前大小: $BEFORE_SIZE"

echo ""
echo "🗑️ 清理临时文件..."

# 1. 清理基础模型（已用于训练）
if [ -d "train/gpt-neo-1.3B" ]; then
    echo "删除 GPT-Neo 1.3B 基础模型 (24GB)..."
    rm -rf train/gpt-neo-1.3B/
fi

# 2. 清理下载缓存
if [ -d "train/hf_cache" ]; then
    echo "删除 HuggingFace 缓存 (1.1GB)..."
    rm -rf train/hf_cache/
fi

# 3. 清理未完成的GPT-Neo 2.7B
if [ -d "train/gpt-neo-2.7B" ]; then
    echo "删除 GPT-Neo 2.7B 未完成下载 (154MB)..."
    rm -rf train/gpt-neo-2.7B/
fi

# 4. 清理TinyLlama实验
if [ -d "train/TinyLlama-1.1B-Chat-v1.0" ]; then
    echo "删除 TinyLlama 实验模型 (2.8GB)..."
    rm -rf train/TinyLlama-1.1B-Chat-v1.0/
fi

# 5. 清理早期训练实验
if [ -d "train/iaq_model_compatible" ]; then
    echo "删除早期GPT2训练实验 (826MB)..."
    rm -rf train/iaq_model_compatible/
fi

# 6. 清理空目录
if [ -d "train/models" ]; then
    echo "删除空的models目录..."
    rm -rf train/models/
fi

# 7. 清理旧的训练脚本（保留最终版本）
if [ -f "train/train_fast.py" ]; then
    echo "删除临时训练脚本..."
    rm -f train/train_fast.py train/train_qlora.py
fi

echo ""
echo "✅ 清理完成！"

# 计算清理后大小
AFTER_SIZE=$(du -sh train/ | cut -f1)
echo "清理后大小: $AFTER_SIZE (原大小: $BEFORE_SIZE)"

echo ""
echo "🎯 保留的核心文件:"
echo "📁 train/iaq_gptneo_model/ - 训练好的模型 (5.5GB)"
echo "📄 train/iaq_dataset*.jsonl - 训练数据 (580KB)"
echo "📄 train/prepare_data.py - 数据准备脚本"
echo "📄 train/train_compatible.py - 训练脚本"

echo ""
echo "💡 如果需要重新训练，可以重新下载基础模型"