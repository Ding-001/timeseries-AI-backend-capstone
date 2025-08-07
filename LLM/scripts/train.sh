#!/bin/bash
# 训练流程脚本

echo "=== IAQ LLM 训练流程 ==="

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 进入训练目录
cd ../train

# 步骤1：准备数据
echo "步骤1: 准备数据..."
python prepare_data.py

# 检查数据文件
if [ ! -f "iaq_dataset_train.jsonl" ]; then
    echo "错误: 训练数据未生成"
    exit 1
fi

echo "数据准备完成:"
echo "  训练集: $(wc -l iaq_dataset_train.jsonl | cut -d' ' -f1) 样本"
echo "  验证集: $(wc -l iaq_dataset_val.jsonl | cut -d' ' -f1) 样本"

# 步骤2：开始训练
echo ""
echo "步骤2: 开始QLoRA训练..."
echo "预计时间: 2-3小时"
echo "显存需求: 8GB+"
echo ""

# 设置环境变量避免警告
export TOKENIZERS_PARALLELISM=false
export CUDA_VISIBLE_DEVICES=0

# 开始训练
python train_qlora.py

# 检查模型文件
if [ -d "iaq_model" ]; then
    echo ""
    echo "=== 训练完成 ==="
    echo "模型保存在: train/iaq_model/"
    ls -lh iaq_model/
else
    echo "错误: 模型训练失败"
    exit 1
fi