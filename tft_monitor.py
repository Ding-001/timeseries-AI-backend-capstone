#!/usr/bin/env python3
"""
TFT预测自动触发监控脚本
监控ETL容器的触发标记文件，自动执行TFT预测
"""

import os
import time
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TFTMonitor:
    def __init__(self):
        self.trigger_file = "/tmp/tft_trigger.flag"
        self.etl_logs_path = "/tmp/etl_logs"  # 映射ETL容器的/app/logs
        self.tft_script_path = "/Users/dingshengyi/9900/tft_forecast/simple_prediction_test.py"
        
        # 确保目录存在
        os.makedirs(self.etl_logs_path, exist_ok=True)
    
    def check_trigger_file(self):
        """检查触发文件是否存在"""
        etl_trigger_file = f"{self.etl_logs_path}/tft_trigger.flag"
        
        if os.path.exists(etl_trigger_file):
            logger.info(f"🔍 发现TFT触发标记: {etl_trigger_file}")
            
            # 读取触发信息
            try:
                with open(etl_trigger_file, 'r') as f:
                    trigger_info = f.read().strip()
                    logger.info(f"触发信息: {trigger_info}")
                
                # 删除触发文件避免重复触发
                os.remove(etl_trigger_file)
                
                return True
            except Exception as e:
                logger.error(f"读取触发文件失败: {e}")
                return False
        
        return False
    
    def run_tft_prediction(self):
        """运行TFT预测"""
        try:
            logger.info("🚀 开始执行TFT预测...")
            
            # 切换到TFT项目目录
            tft_dir = "/Users/dingshengyi/9900/tft_forecast"
            
            # 运行TFT预测脚本
            result = subprocess.run(
                ["python3", "simple_prediction_test.py"],
                cwd=tft_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info("✅ TFT预测执行成功")
                logger.info(f"预测输出: {result.stdout[:500]}...")
                return True
            else:
                logger.error(f"❌ TFT预测执行失败: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("⏰ TFT预测执行超时")
            return False
        except Exception as e:
            logger.error(f"❌ TFT预测执行异常: {str(e)}")
            return False
    
    def setup_volume_mapping(self):
        """设置Docker卷映射以访问ETL容器的日志"""
        try:
            # 检查ETL容器日志目录映射
            cmd = ["docker", "inspect", "9900-iaq-etl-1", "--format", "{{.Mounts}}"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"ETL容器挂载信息: {result.stdout}")
            
            # 创建符号链接指向ETL容器的日志目录（如果有的话）
            # 这里需要根据实际的docker-compose配置调整
            
        except Exception as e:
            logger.warning(f"设置卷映射失败: {e}")
    
    def monitor_loop(self, check_interval=10):
        """监控循环"""
        logger.info(f"🔄 开始监控TFT触发标记 (检查间隔: {check_interval}秒)")
        
        # 初始化设置
        self.setup_volume_mapping()
        
        while True:
            try:
                # 检查触发标记
                if self.check_trigger_file():
                    # 执行TFT预测
                    success = self.run_tft_prediction()
                    
                    if success:
                        logger.info("🎉 TFT预测任务完成")
                    else:
                        logger.error("💥 TFT预测任务失败")
                
                # 等待下次检查
                time.sleep(check_interval)
                
            except KeyboardInterrupt:
                logger.info("👋 监控程序停止")
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                time.sleep(check_interval)

def main():
    """主函数"""
    monitor = TFTMonitor()
    
    # 测试TFT脚本是否可用
    if os.path.exists(monitor.tft_script_path):
        logger.info(f"✅ TFT脚本路径正确: {monitor.tft_script_path}")
    else:
        logger.error(f"❌ TFT脚本不存在: {monitor.tft_script_path}")
        return
    
    # 开始监控
    monitor.monitor_loop()

if __name__ == "__main__":
    main()