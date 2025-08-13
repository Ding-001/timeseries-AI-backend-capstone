#!/bin/bash

# TFT IAQ prediction system environment setup script
# Usage: source setup_env.sh

# Color definitions
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== TFT IAQ environment setup ===${NC}"

# Check if conda is installed
if ! command -v conda &> /dev/null; then
    echo -e "${RED}Error: conda not installed or not in PATH${NC}"
    return 1
fi

# Environment name
ENV_NAME="tft_iaq"

# Check if environment already exists
if conda env list | grep -q "$ENV_NAME"; then
    echo -e "${YELLOW}Environment $ENV_NAME already exists${NC}"
else
    echo -e "${GREEN}Creating conda environment: $ENV_NAME${NC}"
    conda env create -f environment.yml
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Environment created successfully${NC}"
    else
        echo -e "${RED}Environment creation failed${NC}"
        return 1
    fi
fi

# Activate environment
echo -e "${GREEN}Activate environment: $ENV_NAME${NC}"
conda activate $ENV_NAME

# Verify CUDA availability
echo -e "${GREEN}Verify CUDA availability...${NC}"
python -c "
import torch
print(f'PyTorch version: {torch.__version__}')
print(f'CUDA available: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'CUDA version: {torch.version.cuda}')
    print(f'GPU count: {torch.cuda.device_count()}')
    print(f'GPU device: {torch.cuda.get_device_name(0)}')
else:
    print('Note: CUDA not available, will use CPU for training')
"

# Set environment variables
export TFT_ENV_NAME=$ENV_NAME
export CUDA_VISIBLE_DEVICES=0  # use the first GPU

echo -e "${GREEN}Environment setup completed!${NC}"
echo -e "${YELLOW}Tips:${NC}"
echo "- Environment name: $ENV_NAME"
echo "- Before each training run: conda activate $ENV_NAME"
echo "- Or run: source setup_env.sh"
echo ""
echo -e "${GREEN}Next steps:${NC}"
echo "1. Run training script to test environment"
echo "2. Start implementing data loader"