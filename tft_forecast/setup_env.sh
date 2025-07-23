#!/bin/bash

# TFT IAQ预测系统环境设置脚本
# 使用方法: source setup_env.sh

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== TFT IAQ预测系统环境设置 ===${NC}"

# 检查conda是否安装
if ! command -v conda &> /dev/null; then
    echo -e "${RED}错误: conda未安装或不在PATH中${NC}"
    return 1
fi

# 环境名称
ENV_NAME="tft_iaq"

# 检查环境是否已存在
if conda env list | grep -q "$ENV_NAME"; then
    echo -e "${YELLOW}环境 $ENV_NAME 已存在${NC}"
else
    echo -e "${GREEN}创建conda环境: $ENV_NAME${NC}"
    conda env create -f environment.yml
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}环境创建成功${NC}"
    else
        echo -e "${RED}环境创建失败${NC}"
        return 1
    fi
fi

# 激活环境
echo -e "${GREEN}激活环境: $ENV_NAME${NC}"
conda activate $ENV_NAME

# 验证CUDA可用性
echo -e "${GREEN}验证CUDA可用性...${NC}"
python -c "
import torch
print(f'PyTorch版本: {torch.__version__}')
print(f'CUDA可用: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'CUDA版本: {torch.version.cuda}')
    print(f'GPU数量: {torch.cuda.device_count()}')
    print(f'GPU设备: {torch.cuda.get_device_name(0)}')
else:
    print('注意: CUDA不可用，将使用CPU训练')
"

# 设置环境变量
export TFT_ENV_NAME=$ENV_NAME
export CUDA_VISIBLE_DEVICES=0  # 使用第一个GPU

echo -e "${GREEN}环境设置完成！${NC}"
echo -e "${YELLOW}提示：${NC}"
echo "- 环境名称: $ENV_NAME"
echo "- 每次训练前请运行: conda activate $ENV_NAME"
echo "- 或者运行: source setup_env.sh"
echo ""
echo -e "${GREEN}下一步：${NC}"
echo "1. 运行训练脚本测试环境"
echo "2. 开始实现数据加载器"