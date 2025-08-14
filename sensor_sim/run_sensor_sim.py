#!/usr/bin/env python3
"""
sensor simulator entry point
"""

import sys
import os
from pathlib import Path

# add parent directory to Python path, so that sensor_sim module can be imported
sys.path.insert(0, str(Path(__file__).parent.parent))

# import main program
from sensor_sim.main import main

if __name__ == '__main__':
    main()
