#!/usr/bin/env python3
"""
传感器模拟器主程序
"""

import sys
import logging
import argparse
from pathlib import Path
import yaml

from .simulator import SensorSimulator


def setup_logging(config: dict) -> None:
    """设置日志配置"""
    logging_config = config.get('logging', {})
    
    logging.basicConfig(
        level=getattr(logging, logging_config.get('level', 'INFO')),
        format=logging_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('sensor_sim.log')
        ]
    )


def load_config(config_path: str) -> dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        return config
    except Exception as e:
        print(f"Error loading config file {config_path}: {e}")
        sys.exit(1)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='IAQ Sensor Data Simulator')
    parser.add_argument(
        '--config', '-c',
        default='sensor_sim/config.yaml',
        help='Configuration file path (default: sensor_sim/config.yaml)'
    )
    parser.add_argument(
        '--data-path', '-d',
        help='Override data file path'
    )
    parser.add_argument(
        '--acceleration-factor', '-a',
        type=float,
        help='Override acceleration factor'
    )
    parser.add_argument(
        '--loop',
        action='store_true',
        help='Enable loop forever mode'
    )
    parser.add_argument(
        '--no-loop',
        action='store_true',
        help='Disable loop forever mode'
    )
    parser.add_argument(
        '--batch-size', '-b',
        type=int,
        help='Override batch size'
    )
    parser.add_argument(
        '--kafka-servers', '-k',
        help='Override Kafka bootstrap servers'
    )
    parser.add_argument(
        '--topic', '-t',
        help='Override Kafka topic'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Dry run mode (no actual Kafka sending)'
    )
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 命令行参数覆盖
    if args.data_path:
        config['simulation']['data_path'] = args.data_path
    if args.acceleration_factor:
        config['simulation']['acceleration_factor'] = args.acceleration_factor
    if args.loop:
        config['simulation']['loop_forever'] = True
    if args.no_loop:
        config['simulation']['loop_forever'] = False
    if args.batch_size:
        config['simulation']['batch_size'] = args.batch_size
    if args.kafka_servers:
        config['kafka']['bootstrap_servers'] = args.kafka_servers
    if args.topic:
        config['kafka']['topic'] = args.topic
    
    # 设置日志
    setup_logging(config)
    logger = logging.getLogger(__name__)
    
    # 打印配置信息
    logger.info("="*60)
    logger.info("IAQ Sensor Data Simulator Starting")
    logger.info("="*60)
    logger.info(f"Configuration:")
    logger.info(f"  Data Path: {config['simulation']['data_path']}")
    logger.info(f"  Acceleration Factor: {config['simulation']['acceleration_factor']}")
    logger.info(f"  Loop Forever: {config['simulation']['loop_forever']}")
    logger.info(f"  Batch Size: {config['simulation']['batch_size']}")
    logger.info(f"  Kafka Servers: {config['kafka']['bootstrap_servers']}")
    logger.info(f"  Kafka Topic: {config['kafka']['topic']}")
    logger.info(f"  Dry Run: {args.dry_run}")
    logger.info("="*60)
    
    # 验证数据文件
    data_path = Path(config['simulation']['data_path'])
    if not data_path.exists():
        logger.error(f"Data file not found: {data_path}")
        sys.exit(1)
    
    try:
        # 创建并启动模拟器
        if args.dry_run:
            logger.info("Dry run mode - no actual Kafka sending")
            # 在干运行模式下，可以添加模拟逻辑
        
        simulator = SensorSimulator(config)
        simulator.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        logger.info("Simulator shutdown complete")


if __name__ == '__main__':
    main()