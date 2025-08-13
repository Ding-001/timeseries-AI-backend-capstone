#!/usr/bin/env python3
"""
TFT prediction system main entry
complete data pull → prediction → write process
"""

from predictor import TFTPredictor
import os
import sys
import logging
from datetime import datetime

# add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


# configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """main function: execute complete prediction process"""
    logger.info("start TFT prediction process...")
    logger.info(
        f"execution time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # 1. initialize predictor
        logger.info("initialize TFT predictor...")
        predictor = TFTPredictor(model_path="checkpoints/best_model.ckpt")

        # 2. execute complete prediction process: pull data → predict → write to database
        logger.info(
            "execute prediction process (pull data → predict → write to database)...")
        success = predictor.predict_and_save_batch(hours_of_history=48)

        # 3. output results
        if success:
            logger.info("prediction process executed successfully!")
            logger.info(
                "data successfully written to prediction table iaq_predictions_v2")
        else:
            logger.error("prediction process executed failed!")
            return 1

    except Exception as e:
        logger.error(f"prediction process exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

    logger.info("TFT prediction process completed!")
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
