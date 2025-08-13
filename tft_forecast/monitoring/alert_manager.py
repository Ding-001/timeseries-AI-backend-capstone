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
    """Alert data structure"""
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
    """Alert rules"""
    id: str
    name: str
    description: str
    condition: Callable[[Dict[str, Any]], bool]
    level: AlertLevel
    category: str
    cooldown_minutes: int = 30
    enabled: bool = True

class AlertManager:
    """Alert manager"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._default_config()
        self.alerts: List[Alert] = []
        self.alert_rules: List[AlertRule] = []
        self.last_alert_times: Dict[str, datetime] = {}
        self.logger = logger
        
        # Initialize notification channels
        self._init_notification_channels()
        
        # Load default alert rules
        self._load_default_alert_rules()
        
    def _default_config(self) -> Dict:
        """Default configuration"""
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
        """Initialize notification channels"""
        # Create monitoring data directory
        os.makedirs('monitoring_data', exist_ok=True)
        
        # Initialize file logging
        if self.config['channels']['file']['enabled']:
            log_file = self.config['channels']['file']['log_file']
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(file_handler)
    
    def _load_default_alert_rules(self):
        """Load default alert rules"""
        
        # System resource alert rules
        self.add_alert_rule(AlertRule(
            id="cpu_usage_warning",
            name="CPU Usage Warning",
            description="CPU usage exceeds 70%",
            condition=lambda data: data.get('cpu_usage', 0) > 70,
            level=AlertLevel.WARNING,
            category="system_resource",
            cooldown_minutes=15
        ))
        
        self.add_alert_rule(AlertRule(
            id="cpu_usage_critical",
            name="CPU Usage Critical",
            description="CPU usage exceeds 85%",
            condition=lambda data: data.get('cpu_usage', 0) > 85,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=10
        ))
        
        self.add_alert_rule(AlertRule(
            id="memory_usage_warning",
            name="Memory Usage Warning",
            description="Memory usage exceeds 75%",
            condition=lambda data: data.get('memory_usage', 0) > 75,
            level=AlertLevel.WARNING,
            category="system_resource",
            cooldown_minutes=15
        ))
        
        self.add_alert_rule(AlertRule(
            id="memory_usage_critical",
            name="Memory Usage Critical",
            description="Memory usage exceeds 90%",
            condition=lambda data: data.get('memory_usage', 0) > 90,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=10
        ))
        
        self.add_alert_rule(AlertRule(
            id="disk_usage_critical",
            name="Disk Usage Critical",
            description="Disk usage exceeds 95%",
            condition=lambda data: data.get('disk_usage', 0) > 95,
            level=AlertLevel.CRITICAL,
            category="system_resource",
            cooldown_minutes=30
        ))
        
        # Database connection alert rules
        self.add_alert_rule(AlertRule(
            id="database_connection_failed",
            name="Database Connection Failed",
            description="Unable to connect to database",
            condition=lambda data: not data.get('database_status', True),
            level=AlertLevel.CRITICAL,
            category="database",
            cooldown_minutes=5
        ))
        
        # Model status alert rules
        self.add_alert_rule(AlertRule(
            id="model_files_missing",
            name="Model Files Missing",
            description="Critical model files unavailable",
            condition=lambda data: not data.get('model_status', True),
            level=AlertLevel.CRITICAL,
            category="model",
            cooldown_minutes=60
        ))
        
        # Prediction status alert rules
        self.add_alert_rule(AlertRule(
            id="prediction_data_stale",
            name="Prediction Data Stale",
            description="Prediction data not updated for over 2 hours",
            condition=lambda data: not data.get('prediction_status', True),
            level=AlertLevel.WARNING,
            category="prediction",
            cooldown_minutes=30
        ))
        
        # Performance alert rules
        self.add_alert_rule(AlertRule(
            id="prediction_latency_high",
            name="Prediction Latency High",
            description="Prediction latency exceeds 300 seconds",
            condition=lambda data: data.get('prediction_latency', 0) > 300,
            level=AlertLevel.WARNING,
            category="performance",
            cooldown_minutes=20
        ))
        
        self.add_alert_rule(AlertRule(
            id="prediction_latency_critical",
            name="Prediction Latency Critical",
            description="Prediction latency exceeds 600 seconds",
            condition=lambda data: data.get('prediction_latency', 0) > 600,
            level=AlertLevel.CRITICAL,
            category="performance",
            cooldown_minutes=15
        ))
    
    def add_alert_rule(self, rule: AlertRule):
        """Add alert rule"""
        # Check if rule with same ID already exists
        existing_rule = next((r for r in self.alert_rules if r.id == rule.id), None)
        if existing_rule:
            self.logger.warning(f"Alert rule {rule.id} already exists, will be replaced")
            self.alert_rules.remove(existing_rule)
        
        self.alert_rules.append(rule)
        self.logger.info(f"Added alert rule: {rule.name}")
    
    def remove_alert_rule(self, rule_id: str) -> bool:
        """Remove alert rule"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            self.alert_rules.remove(rule)
            self.logger.info(f"Removed alert rule: {rule.name}")
            return True
        return False
    
    def enable_alert_rule(self, rule_id: str) -> bool:
        """Enable alert rule"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            rule.enabled = True
            self.logger.info(f"Enabled alert rule: {rule.name}")
            return True
        return False
    
    def disable_alert_rule(self, rule_id: str) -> bool:
        """Disable alert rule"""
        rule = next((r for r in self.alert_rules if r.id == rule_id), None)
        if rule:
            rule.enabled = False
            self.logger.info(f"Disabled alert rule: {rule.name}")
            return True
        return False
    
    def check_system_alerts(self, system_health: SystemHealth, performance: PerformanceMetrics) -> List[Alert]:
        """Check system alerts"""
        triggered_alerts = []
        
        # Build check data
        check_data = {
            'cpu_usage': system_health.cpu_usage,
            'memory_usage': system_health.memory_usage,
            'disk_usage': system_health.disk_usage,
            'database_status': system_health.database_status,
            'model_status': system_health.model_status,
            'prediction_status': system_health.prediction_status,
            'prediction_latency': performance.prediction_latency
        }
        
        # Check all enabled alert rules
        for rule in self.alert_rules:
            if not rule.enabled:
                continue
            
            try:
                # Check cooldown time
                if self._is_in_cooldown(rule.id, rule.cooldown_minutes):
                    continue
                
                # Evaluate condition
                if rule.condition(check_data):
                    alert = self._create_alert(rule, check_data)
                    triggered_alerts.append(alert)
                    self.alerts.append(alert)
                    self.last_alert_times[rule.id] = datetime.now()
                    
            except Exception as e:
                self.logger.error(f"Alert rule {rule.id} evaluation failed: {e}")
        
        return triggered_alerts
    
    def _is_in_cooldown(self, rule_id: str, cooldown_minutes: int) -> bool:
        """Check if in cooldown period"""
        if rule_id not in self.last_alert_times:
            return False
        
        last_time = self.last_alert_times[rule_id]
        cooldown_period = timedelta(minutes=cooldown_minutes)
        return datetime.now() - last_time < cooldown_period
    
    def _create_alert(self, rule: AlertRule, data: Dict[str, Any]) -> Alert:
        """Create alert"""
        alert_id = f"{rule.id}_{int(datetime.now().timestamp())}"
        
        # Generate detailed message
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
        """Generate alert message"""
        base_message = rule.description
        
        # Add specific values based on rule type
        if 'cpu_usage' in rule.id:
            base_message += f" (Current: {data.get('cpu_usage', 0):.1f}%)"
        elif 'memory_usage' in rule.id:
            base_message += f" (Current: {data.get('memory_usage', 0):.1f}%)"
        elif 'disk_usage' in rule.id:
            base_message += f" (Current: {data.get('disk_usage', 0):.1f}%)"
        elif 'prediction_latency' in rule.id:
            base_message += f" (Current: {data.get('prediction_latency', 0):.1f} seconds)"
        
        # Add timestamp
        base_message += f" [Check time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]"
        
        return base_message
    
    def send_alerts(self, alerts: List[Alert]):
        """Send alerts"""
        if not alerts:
            return
        
        for alert in alerts:
            self._send_to_channels(alert)
    
    def _send_to_channels(self, alert: Alert):
        """Send alert to all channels"""
        channels = self.config['channels']
        
        # Console output
        if channels['console']['enabled']:
            self._send_to_console(alert)
        
        # File log
        if channels['file']['enabled']:
            self._send_to_file(alert)
        
        # Email notification
        if channels['email']['enabled']:
            self._send_to_email(alert)
        
        # Webhook notification
        if channels['webhook']['enabled']:
            self._send_to_webhook(alert)
    
    def _send_to_console(self, alert: Alert):
        """Send to console"""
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
        """Send to file"""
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
            self.logger.error(f"Failed to write alert log file: {e}")
    
    def _send_to_email(self, alert: Alert):
        """Send email notification"""
        email_config = self.config['channels']['email']
        
        try:
            # Create email
            msg = MIMEMultipart()
            msg['From'] = email_config['from_address']
            msg['To'] = ', '.join(email_config['to_addresses'])
            msg['Subject'] = f"[TFT System Alert] {alert.level.value.upper()}: {alert.title}"
            
            # Email body
            body = f"""
TFT Prediction System Alert Notification

Alert Level: {alert.level.value.upper()}
Alert Title: {alert.title}
Alert Message: {alert.message}
Occurrence Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
Alert Source: {alert.source}
Alert Category: {alert.category}

This is an automatically generated alert notification, please handle promptly.

---
TFT Prediction System Monitoring
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Send email
            with smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port']) as server:
                server.starttls()
                server.login(email_config['username'], email_config['password'])
                server.send_message(msg)
            
            self.logger.info(f"Email alert sent: {alert.title}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
    
    def _send_to_webhook(self, alert: Alert):
        """Send to Webhook"""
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
                self.logger.info(f"Webhook alert sent: {alert.title}")
            else:
                self.logger.error(f"Webhook alert send failed: HTTP {response.status_code}")
                
        except Exception as e:
            self.logger.error(f"Failed to send webhook alert: {e}")
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """Acknowledge alert"""
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if alert and not alert.acknowledged:
            alert.acknowledged = True
            alert.acknowledged_by = acknowledged_by
            alert.acknowledged_at = datetime.now()
            self.logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
            return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve alert"""
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if alert and not alert.resolved:
            alert.resolved = True
            alert.resolved_at = datetime.now()
            self.logger.info(f"Alert {alert_id} resolved")
            return True
        return False
    
    def get_active_alerts(self) -> List[Alert]:
        """Get active alerts"""
        return [alert for alert in self.alerts if not alert.resolved]
    
    def get_alerts_by_level(self, level: AlertLevel) -> List[Alert]:
        """Get alerts by level"""
        return [alert for alert in self.alerts if alert.level == level]
    
    def get_alerts_by_category(self, category: str) -> List[Alert]:
        """Get alerts by category"""
        return [alert for alert in self.alerts if alert.category == category]
    
    def cleanup_old_alerts(self):
        """Clean up expired alerts"""
        retention_days = self.config['alert_retention_days']
        cutoff_time = datetime.now() - timedelta(days=retention_days)
        
        before_count = len(self.alerts)
        self.alerts = [alert for alert in self.alerts if alert.timestamp > cutoff_time]
        after_count = len(self.alerts)
        
        cleaned_count = before_count - after_count
        if cleaned_count > 0:
            self.logger.info(f"Cleaned up {cleaned_count} expired alerts")
    
    def generate_alert_summary(self) -> Dict[str, Any]:
        """Generate alert summary"""
        active_alerts = self.get_active_alerts()
        
        # Statistics by level
        level_counts = {}
        for level in AlertLevel:
            level_counts[level.value] = len([a for a in active_alerts if a.level == level])
        
        # Statistics by category
        category_counts = {}
        for alert in active_alerts:
            category_counts[alert.category] = category_counts.get(alert.category, 0) + 1
        
        # Alert statistics for last 24 hours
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
        """Execute monitoring and alert checks"""
        try:
            # 1. Get system health status
            health = system_monitor.check_system_health()
            
            # 2. Get performance metrics
            performance = system_monitor.measure_prediction_performance()
            
            # 3. Check alerts
            triggered_alerts = self.check_system_alerts(health, performance)
            
            # 4. Send alerts
            if triggered_alerts:
                self.send_alerts(triggered_alerts)
            
            # 5. Clean up expired alerts
            self.cleanup_old_alerts()
            
            # 6. Generate monitoring results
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
            self.logger.error(f"Monitoring and alert check failed: {e}")
            return {
                'monitor_time': datetime.now().isoformat(),
                'error': str(e),
                'system_healthy': False
            }

# Usage example
if __name__ == "__main__":
    from monitoring.system_monitor import SystemMonitor
    
    # Database configuration
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # Create monitor and alert manager
    system_monitor = SystemMonitor(db_config)
    alert_manager = AlertManager()
    
    # Execute monitoring and alerts
    result = alert_manager.monitor_and_alert(system_monitor)
    
    print("=" * 60)
    print("TFT system monitoring and alert results")
    print("=" * 60)
    print(json.dumps(result, ensure_ascii=False, indent=2))