"""
Alert management module
Responsible for automated alerts and notifications in TFT prediction system
"""

import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

from monitoring.system_monitor import SystemMonitor, SystemHealth, PerformanceMetrics

logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    """Alert levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class AlertChannel(Enum):
    """Alert channels"""
    EMAIL = "email"
    FILE = "file"
    CONSOLE = "console"
    WEBHOOK = "webhook"

@dataclass
class Alert:
    """警报数据结构"""
    id: str
    level: AlertLevel
    title: str
    message: str
    timestamp: datetime
    source: str
    category: str
    data: Optional[Dict[str, Any]] = None
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None

@dataclass
class AlertRule:
    """警报规则"""
    id: str
    name: str
    description: str
    condition: Callable[[Dict[str, Any]], bool]
    level: AlertLevel
    category: str
    cooldown_minutes: int = 30
    enabled: bool = True

class AlertManager:
    """警报管理器"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._default_config()
        self.alerts: List[Alert] = []
        self.alert_rules: List[AlertRule] = []
        self.last_alert_times: Dict[str, datetime] = {}
        self.logger = logger
        
        # 初始化通知渠道
        self._init_notification_channels()
        
        # 加载默认警报规则
        self._load_default_alert_rules()
        
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            'channels': {
                'email': {
                    'enabled': False,
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'username': '',
                    'password': '',
                    'from_address': '',
                    'to_addresses': []
                },
                'file': {
                    'enabled': True,
                    'log_file': 'monitoring_data/alerts.log'
                },
                'console': {
                    'enabled': True
                },
                'webhook': {
                    'enabled': False,
                    'url': '',
                    'timeout': 10
                }
            },
            'alert_retention_days': 7,
            'max_alerts_per_hour': 50
        }
    
    def _init_notification_channels(self):
        """初始化通知渠道"""
        # 创建监控数据目录
        os.makedirs('monitoring_data', exist_ok=True)
        
        # 初始化文件日志
        if self.config['channels']['file']['enabled']:
            log_file = self.config['channels']['file']['log_file']
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(file_handler)
    
    def _load_default_alert_rules(self):
        """加载默认警报规则"""
        
        # 系统资源警报规则
        self.add_alert_rule(AlertRule(
            id="cpu_usage_warning",
            name="CPU使用率警告",
            description="CPU使用率超过70%",
            condition=lambda data: data.get('cpu_usage', 0) > 70,
            level=AlertLevel.WARNING,
            category="system_resource",
            cooldown_minutes=15
        ))
        
        self.add_alert_rule(AlertRule(
            id="cpu_usage_critical",
            name="CPU使用率严重",
            description="CPU使用率超过85%",
            condition=lambda data: data.get('cpu_usage', 0) > 85,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=10
        ))
        
        self.add_alert_rule(AlertRule(
            id="memory_usage_warning",
            name="内存使用率警告",
            description="内存使用率超过75%",
            condition=lambda data: data.get('memory_usage', 0) > 75,
            level=AlertLevel.WARNING,
            category="system_resource",
            cooldown_minutes=15
        ))
        
        self.add_alert_rule(AlertRule(
            id="memory_usage_critical",
            name="内存使用率严重",
            description="内存使用率超过90%",
            condition=lambda data: data.get('memory_usage', 0) > 90,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=10
        ))
        
        self.add_alert_rule(AlertRule(
            id="disk_usage_critical",
            name="磁盘使用率严重",
            description="磁盘使用率超过95%",
            condition=lambda data: data.get('disk_usage', 0) > 95,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=30
        ))
        
        # 数据库连接警报规则
        self.add_alert_rule(AlertRule(
            id="database_connection_failed",
            name="数据库连接失败",
            description="无法连接到数据库",
            condition=lambda data: not data.get('database_status', True),
            level=AlertLevel.CRITICAL,
            category="database",
            cooldown_minutes=5
        ))
        
        # 模型状态警报规则
        self.add_alert_rule(AlertRule(
            id="model_files_missing",
            name="模型文件缺失",
            description="关键模型文件不可用",
            condition=lambda data: not data.get('model_status', True),
            level=AlertLevel.CRITICAL,
            category="model",
            cooldown_minutes=60
        ))
        
        # 预测状态警报规则
        self.add_alert_rule(AlertRule(
            id="prediction_data_stale",
            name="预测数据过期",
            description="预测数据超过2小时未更新",
            condition=lambda data: not data.get('prediction_status', True),
            level=AlertLevel.WARNING,
            category="prediction",
            cooldown_minutes=30
        ))
        
        # 性能警报规则
        self.add_alert_rule(AlertRule(
            id="prediction_latency_high",
            name="预测延迟过高",
            description="预测延迟超过300秒",
            condition=lambda data: data.get('prediction_latency', 0) > 300,
            level=AlertLevel.WARNING,
            category="performance",
            cooldown_minutes=20
        ))
        
        self.add_alert_rule(AlertRule(
            id="prediction_latency_critical",
            name="预测延迟严重",
            description="预测延迟超过600秒",
            condition=lambda data: data.get('prediction_latency', 0) > 600,
            level=AlertLevel.CRITICAL,
            category="performance",
            cooldown_minutes=15
        ))
    
    def add_alert_rule(self, rule: AlertRule):
        """添加警报规则"""
        # 检查是否已存在相同ID的规则
        existing_rule = next((r for r in self.alert_rules if r.id == rule.id), None)
        if existing_rule:
            self.logger.warning(f"警报规则 {rule.id} 已存在，将被替换")
            self.alert_rules.remove(existing_rule)
        
        self.alert_rules.append(rule)
        self.logger.info(f"添加警报规则: {rule.name}")
    
    def remove_alert_rule(self, rule_id: str) -> bool:
        """移除警报规则"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            self.alert_rules.remove(rule)
            self.logger.info(f"移除警报规则: {rule.name}")
            return True
        return False
    
    def enable_alert_rule(self, rule_id: str) -> bool:
        """启用警报规则"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            rule.enabled = True
            self.logger.info(f"启用警报规则: {rule.name}")
            return True
        return False
    
    def disable_alert_rule(self, rule_id: str) -> bool:
        """禁用警报规则"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            rule.enabled = False
            self.logger.info(f"禁用警报规则: {rule.name}")
            return True
        return False
    
    def check_system_alerts(self, system_health: SystemHealth, performance: PerformanceMetrics) -> List[Alert]:
        """检查系统警报"""
        triggered_alerts = []
        
        # 构建检查数据
        check_data = {
            'cpu_usage': system_health.cpu_usage,
            'memory_usage': system_health.memory_usage,
            'disk_usage': system_health.disk_usage,
            'database_status': system_health.database_status,
            'model_status': system_health.model_status,
            'prediction_status': system_health.prediction_status,
            'prediction_latency': performance.prediction_latency
        }
        
        # 检查所有启用的警报规则
        for rule in self.alert_rules:
            if not rule.enabled:
                continue
            
            try:
                # 检查冷却时间
                if self._is_in_cooldown(rule.id, rule.cooldown_minutes):
                    continue
                
                # 评估条件
                if rule.condition(check_data):
                    alert = self._create_alert(rule, check_data)
                    triggered_alerts.append(alert)
                    self.alerts.append(alert)
                    self.last_alert_times[rule.id] = datetime.now()
                    
            except Exception as e:
                self.logger.error(f"警报规则 {rule.id} 评估失败: {e}")
        
        return triggered_alerts
    
    def _is_in_cooldown(self, rule_id: str, cooldown_minutes: int) -> bool:
        """检查是否在冷却期内"""
        if rule_id not in self.last_alert_times:
            return False
        
        last_time = self.last_alert_times[rule_id]
        cooldown_period = timedelta(minutes=cooldown_minutes)
        return datetime.now() - last_time < cooldown_period
    
    def _create_alert(self, rule: AlertRule, data: Dict[str, Any]) -> Alert:
        """创建警报"""
        alert_id = f"{rule.id}_{int(datetime.now().timestamp())}"
        
        # 生成详细消息
        message = self._generate_alert_message(rule, data)
        
        return Alert(
            id=alert_id,
            level=rule.level,
            title=rule.name,
            message=message,
            timestamp=datetime.now(),
            source="system_monitor",
            category=rule.category,
            data=data
        )
    
    def _generate_alert_message(self, rule: AlertRule, data: Dict[str, Any]) -> str:
        """生成警报消息"""
        base_message = rule.description
        
        # 根据规则类型添加具体数值
        if 'cpu_usage' in rule.id:
            base_message += f" (当前: {data.get('cpu_usage', 0):.1f}%)"
        elif 'memory_usage' in rule.id:
            base_message += f" (当前: {data.get('memory_usage', 0):.1f}%)"
        elif 'disk_usage' in rule.id:
            base_message += f" (当前: {data.get('disk_usage', 0):.1f}%)"
        elif 'prediction_latency' in rule.id:
            base_message += f" (当前: {data.get('prediction_latency', 0):.1f}秒)"
        
        # 添加时间戳
        base_message += f" [检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]"
        
        return base_message
    
    def send_alerts(self, alerts: List[Alert]):
        """发送警报"""
        if not alerts:
            return
        
        for alert in alerts:
            self._send_to_channels(alert)
    
    def _send_to_channels(self, alert: Alert):
        """发送警报到各个通道"""
        channels = self.config['channels']
        
        # 控制台输出
        if channels['console']['enabled']:
            self._send_to_console(alert)
        
        # 文件日志
        if channels['file']['enabled']:
            self._send_to_file(alert)
        
        # 邮件通知
        if channels['email']['enabled']:
            self._send_to_email(alert)
        
        # Webhook通知
        if channels['webhook']['enabled']:
            self._send_to_webhook(alert)
    
    def _send_to_console(self, alert: Alert):
        """发送到控制台"""
        level_icons = {
            AlertLevel.INFO: "INFO",
            AlertLevel.WARNING: "WARNING",
            AlertLevel.CRITICAL: "CRITICAL",
            AlertLevel.EMERGENCY: "EMERGENCY"
        }
        
        icon = level_icons.get(alert.level, "UNKNOWN")
        print(f"{icon} [{alert.level.value.upper()}] {alert.title}")
        print(f"   {alert.message}")
        print(f"   Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    def _send_to_file(self, alert: Alert):
        """发送到文件"""
        alert_data = {
            'id': alert.id,
            'level': alert.level.value,
            'title': alert.title,
            'message': alert.message,
            'timestamp': alert.timestamp.isoformat(),
            'source': alert.source,
            'category': alert.category,
            'data': alert.data
        }
        
        log_line = json.dumps(alert_data, ensure_ascii=False)
        
        try:
            log_file = self.config['channels']['file']['log_file']
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_line + '\n')
        except Exception as e:
            self.logger.error(f"写入警报日志文件失败: {e}")
    
    def _send_to_email(self, alert: Alert):
        """发送邮件通知"""
        email_config = self.config['channels']['email']
        
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = email_config['from_address']
            msg['To'] = ', '.join(email_config['to_addresses'])
            msg['Subject'] = f"[TFT系统警报] {alert.level.value.upper()}: {alert.title}"
            
            # 邮件正文
            body = f"""
TFT预测系统警报通知

警报级别: {alert.level.value.upper()}
警报标题: {alert.title}
警报消息: {alert.message}
发生时间: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
警报来源: {alert.source}
警报类别: {alert.category}

这是一条自动生成的警报通知，请及时处理。

---
TFT预测系统监控
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 发送邮件
            with smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port']) as server:
                server.starttls()
                server.login(email_config['username'], email_config['password'])
                server.send_message(msg)
            
            self.logger.info(f"邮件警报已发送: {alert.title}")
            
        except Exception as e:
            self.logger.error(f"发送邮件警报失败: {e}")
    
    def _send_to_webhook(self, alert: Alert):
        """发送到Webhook"""
        webhook_config = self.config['channels']['webhook']
        
        try:
            import requests
            
            payload = {
                'alert_id': alert.id,
                'level': alert.level.value,
                'title': alert.title,
                'message': alert.message,
                'timestamp': alert.timestamp.isoformat(),
                'source': alert.source,
                'category': alert.category,
                'data': alert.data
            }
            
            response = requests.post(
                webhook_config['url'],
                json=payload,
                timeout=webhook_config['timeout']
            )
            
            if response.status_code == 200:
                self.logger.info(f"Webhook警报已发送: {alert.title}")
            else:
                self.logger.error(f"Webhook警报发送失败: HTTP {response.status_code}")
                
        except Exception as e:
            self.logger.error(f"发送Webhook警报失败: {e}")
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """确认警报"""
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if alert and not alert.acknowledged:
            alert.acknowledged = True
            alert.acknowledged_by = acknowledged_by
            alert.acknowledged_at = datetime.now()
            self.logger.info(f"警报 {alert_id} 已被 {acknowledged_by} 确认")
            return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """解决警报"""
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if alert and not alert.resolved:
            alert.resolved = True
            alert.resolved_at = datetime.now()
            self.logger.info(f"警报 {alert_id} 已解决")
            return True
        return False
    
    def get_active_alerts(self) -> List[Alert]:
        """获取活跃警报"""
        return [alert for alert in self.alerts if not alert.resolved]
    
    def get_alerts_by_level(self, level: AlertLevel) -> List[Alert]:
        """按级别获取警报"""
        return [alert for alert in self.alerts if alert.level == level]
    
    def get_alerts_by_category(self, category: str) -> List[Alert]:
        """按类别获取警报"""
        return [alert for alert in self.alerts if alert.category == category]
    
    def cleanup_old_alerts(self):
        """清理过期警报"""
        retention_days = self.config['alert_retention_days']
        cutoff_time = datetime.now() - timedelta(days=retention_days)
        
        before_count = len(self.alerts)
        self.alerts = [alert for alert in self.alerts if alert.timestamp > cutoff_time]
        after_count = len(self.alerts)
        
        cleaned_count = before_count - after_count
        if cleaned_count > 0:
            self.logger.info(f"清理了 {cleaned_count} 条过期警报")
    
    def generate_alert_summary(self) -> Dict[str, Any]:
        """生成警报摘要"""
        active_alerts = self.get_active_alerts()
        
        # 按级别统计
        level_counts = {}
        for level in AlertLevel:
            level_counts[level.value] = len([a for a in active_alerts if a.level == level])
        
        # 按类别统计
        category_counts = {}
        for alert in active_alerts:
            category_counts[alert.category] = category_counts.get(alert.category, 0) + 1
        
        # 最近24小时的警报统计
        last_24h = datetime.now() - timedelta(hours=24)
        recent_alerts = [a for a in self.alerts if a.timestamp > last_24h]
        
        return {
            'summary_time': datetime.now().isoformat(),
            'total_alerts': len(self.alerts),
            'active_alerts': len(active_alerts),
            'alerts_24h': len(recent_alerts),
            'level_breakdown': level_counts,
            'category_breakdown': category_counts,
            'alert_rules_count': len(self.alert_rules),
            'enabled_rules_count': len([r for r in self.alert_rules if r.enabled])
        }
    
    def monitor_and_alert(self, system_monitor: SystemMonitor) -> Dict[str, Any]:
        """执行监控和警报检查"""
        try:
            # 1. 获取系统健康状态
            health = system_monitor.check_system_health()
            
            # 2. 获取性能指标
            performance = system_monitor.measure_prediction_performance()
            
            # 3. 检查警报
            triggered_alerts = self.check_system_alerts(health, performance)
            
            # 4. 发送警报
            if triggered_alerts:
                self.send_alerts(triggered_alerts)
            
            # 5. 清理过期警报
            self.cleanup_old_alerts()
            
            # 6. 生成监控结果
            result = {
                'monitor_time': datetime.now().isoformat(),
                'system_healthy': health.overall_healthy,
                'triggered_alerts_count': len(triggered_alerts),
                'triggered_alerts': [
                    {
                        'id': alert.id,
                        'level': alert.level.value,
                        'title': alert.title,
                        'message': alert.message
                    } for alert in triggered_alerts
                ],
                'alert_summary': self.generate_alert_summary()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"监控和警报检查失败: {e}")
            return {
                'monitor_time': datetime.now().isoformat(),
                'error': str(e),
                'system_healthy': False
            }

# 使用示例
if __name__ == "__main__":
    from monitoring.system_monitor import SystemMonitor
    
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # 创建监控器和警报管理器
    system_monitor = SystemMonitor(db_config)
    alert_manager = AlertManager()
    
    # 执行监控和警报
    result = alert_manager.monitor_and_alert(system_monitor)
    
    print("=" * 60)
    print("TFT system monitoring and alert results")
    print("=" * 60)
    print(json.dumps(result, ensure_ascii=False, indent=2))