#!/usr/bin/env python3
"""
TFT prediction automatic trigger monitoring script
monitor the trigger file of the ETL container
automatically execute TFT prediction
"""

import os
import time
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TFTMonitor:
    def __init__(self):
        self.trigger_file = "/tmp/tft_trigger.flag"
        self.etl_logs_path = "/tmp/etl_logs"  # map the ETL container's /app/logs
        self.tft_script_path = "/Users/dingshengyi/9900/tft_forecast/simple_prediction_test.py"

        # ensure the directory exists
        os.makedirs(self.etl_logs_path, exist_ok=True)

    def check_trigger_file(self):
        """check if the trigger file exists"""
        etl_trigger_file = f"{self.etl_logs_path}/tft_trigger.flag"

        if os.path.exists(etl_trigger_file):
            logger.info(f"Found TFT trigger: {etl_trigger_file}")

            # read the trigger information
            try:
                with open(etl_trigger_file, 'r') as f:
                    trigger_info = f.read().strip()
                    logger.info(f"Trigger information: {trigger_info}")

                # delete the trigger file to avoid repeated triggers
                os.remove(etl_trigger_file)

                return True
            except Exception as e:
                logger.error(f"Failed to read the trigger file: {e}")
                return False

        return False

    def run_tft_prediction(self):
        """run TFT prediction"""
        try:
            logger.info("Starting TFT prediction...")

            # switch to the TFT project directory
            tft_dir = "/Users/dingshengyi/9900/tft_forecast"

            # run the TFT prediction script
            result = subprocess.run(
                ["python3", "simple_prediction_test.py"],
                cwd=tft_dir,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode == 0:
                logger.info("TFT prediction executed successfully")
                logger.info(f"Prediction output: {result.stdout[:500]}...")
                return True
            else:
                logger.error(
                    f"TFT prediction execution failed: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error("TFT prediction execution timeout")
            return False
        except Exception as e:
            logger.error(f"TFT prediction execution exception: {str(e)}")
            return False

    def setup_volume_mapping(self):
        """set Docker volume mapping to access the ETL container's logs"""
        try:
            # check the ETL container's log directory mapping
            cmd = ["docker", "inspect", "9900-iaq-etl-1",
                   "--format", "{{.Mounts}}"]
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                logger.info(
                    f"ETL container mount information: {result.stdout}")

            # create a symbolic link to the ETL container's log directory (if any)
            # here we need to adjust the docker-compose configuration according to the actual situation

        except Exception as e:
            logger.warning(f"Failed to set volume mapping: {e}")

    def monitor_loop(self, check_interval=10):
        """monitor loop"""
        logger.info(
            f"Starting to monitor TFT trigger (check interval: {check_interval} seconds)")

        # initialize the settings
        self.setup_volume_mapping()

        while True:
            try:
                # check the trigger file
                if self.check_trigger_file():
                    # execute TFT prediction
                    success = self.run_tft_prediction()

                    if success:
                        logger.info("TFT prediction task completed")
                    else:
                        logger.error("TFT prediction task failed")

                # Wait for next check
                time.sleep(check_interval)

            except KeyboardInterrupt:
                logger.info("Monitor program stopped")
                break
            except Exception as e:
                logger.error(f"Monitor loop exception: {e}")
                time.sleep(check_interval)


def main():
    """main function"""
    monitor = TFTMonitor()

    # Test if TFT script is available
    if os.path.exists(monitor.tft_script_path):
        logger.info(f"TFT script path is correct: {monitor.tft_script_path}")
    else:
        logger.error(f"TFT script does not exist: {monitor.tft_script_path}")
        return

    # start monitoring
    monitor.monitor_loop()


if __name__ == "__main__":
    main()
