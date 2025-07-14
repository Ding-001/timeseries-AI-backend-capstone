#!/usr/bin/env python3
"""
传感器模拟器启动脚本
"""

import sys
import os
from pathlib import Path

# 添加父目录到Python路径，使得可以导入sensor_sim模块
sys.path.insert(0, str(Path(__file__).parent.parent))

# 导入主程序
from sensor_sim.main import main

if __name__ == '__main__':
    main()