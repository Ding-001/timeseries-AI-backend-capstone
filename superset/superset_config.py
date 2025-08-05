import os
from superset.config import *

# 数据库配置
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')

# 安全配置
SECRET_KEY = os.environ.get('SUPERSET_SECRET_KEY', 'your-secret-key-here')

# 启用功能标志
FEATURE_FLAGS = {
    "ENABLE_TEMPLATE_PROCESSING": True,
    "DASHBOARD_NATIVE_FILTERS": True,
    "DASHBOARD_CROSS_FILTERS": True,
    "DASHBOARD_RBAC": True,
    "ENABLE_EXPLORE_JSON_CSRF_PROTECTION": False,
    "ENABLE_SUPERSET_META_DB": True,
}

# 缓存配置
CACHE_CONFIG = {
    'CACHE_TYPE': 'simple',
}

# 允许跨域访问
ENABLE_CORS = True

# Web服务器配置
WEBSERVER_TIMEOUT = 60

# 查询限制
SUPERSET_WEBSERVER_PORT = 8088
ROW_LIMIT = 50000
VIZ_ROW_LIMIT = 10000

# 允许文件上传
UPLOAD_FOLDER = '/tmp/superset_uploads/'
IMG_UPLOAD_FOLDER = '/tmp/superset_uploads/'
IMG_UPLOAD_URL = '/static/uploads/'

# 邮件配置（可选）
SMTP_HOST = 'localhost'
SMTP_STARTTLS = True
SMTP_SSL = False
SMTP_USER = 'superset'
SMTP_PORT = 25
SMTP_PASSWORD = 'superset'
SMTP_MAIL_FROM = 'superset@example.com'

# 时区配置
DEFAULT_TIMEZONE = "UTC"

# 日志配置
ENABLE_TIME_ROTATE = True
TIME_ROTATE_LOG_LEVEL = 'DEBUG'
FILENAME = os.path.join(os.environ.get('SUPERSET_HOME', '/app/superset_home'), 'superset.log')

# CSV导出配置
CSV_EXPORT = {
    'encoding': 'utf-8',
}

# 自定义安全管理器（如果需要）
# CUSTOM_SECURITY_MANAGER = CustomSecurityManager

# 数据源配置
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 10,
    'pool_timeout': 20,
    'pool_recycle': -1,
    'max_overflow': 0,
}

# 英文界面设置
LANGUAGES = {
    'en': {'flag': 'us', 'name': 'English'},
}
# 设置默认语言为英文
BABEL_DEFAULT_LOCALE = 'en'
BABEL_DEFAULT_TIMEZONE = 'UTC'