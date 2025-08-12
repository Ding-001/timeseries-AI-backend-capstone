#!/bin/bash
# Background training script with progress monitoring

cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM/train

# Activate environment and start training in background
echo "Starting background training..."
source /home/jeffery/anaconda3/bin/activate iaq_llm
nohup python train_compatible.py > train_background.log 2>&1 &

# Record process ID
TRAIN_PID=$!
echo "Training process ID: $TRAIN_PID"
echo $TRAIN_PID > train.pid

echo "You can monitor progress through:"
echo "   View logs: tail -f train_background.log"
echo "   Check process: ps aux | grep $TRAIN_PID"
echo "   Stop training: kill $TRAIN_PID"
echo ""
echo "Training started in background, logs saved to train_background.log"