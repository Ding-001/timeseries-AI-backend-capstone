import os
from superset.config import *

# database configuration
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')

# security configuration
SECRET_KEY = os.environ.get('SUPERSET_SECRET_KEY', 'your-secret-key-here')

# enable feature flags
FEATURE_FLAGS = {
    "ENABLE_TEMPLATE_PROCESSING": True,
    "DASHBOARD_NATIVE_FILTERS": True,
    "DASHBOARD_CROSS_FILTERS": True,
    "DASHBOARD_RBAC": True,
    "ENABLE_EXPLORE_JSON_CSRF_PROTECTION": False,
    "ENABLE_SUPERSET_META_DB": True,
}

# cache configuration
CACHE_CONFIG = {
    'CACHE_TYPE': 'simple',
}

# allow cross-origin access
ENABLE_CORS = True

# web server configuration
WEBSERVER_TIMEOUT = 60

# query limit
SUPERSET_WEBSERVER_PORT = 8088
ROW_LIMIT = 50000
VIZ_ROW_LIMIT = 10000

# allow file upload
UPLOAD_FOLDER = '/tmp/superset_uploads/'
IMG_UPLOAD_FOLDER = '/tmp/superset_uploads/'
IMG_UPLOAD_URL = '/static/uploads/'

# email configuration (optional)
SMTP_HOST = 'localhost'
SMTP_STARTTLS = True
SMTP_SSL = False
SMTP_USER = 'superset'
SMTP_PORT = 25
SMTP_PASSWORD = 'superset'
SMTP_MAIL_FROM = 'superset@example.com'

# timezone configuration
DEFAULT_TIMEZONE = "UTC"

# log configuration
ENABLE_TIME_ROTATE = True
TIME_ROTATE_LOG_LEVEL = 'DEBUG'
FILENAME = os.path.join(os.environ.get(
    'SUPERSET_HOME', '/app/superset_home'), 'superset.log')

# CSV export configuration
CSV_EXPORT = {
    'encoding': 'utf-8',
}

# custom security manager (if needed)
# CUSTOM_SECURITY_MANAGER = CustomSecurityManager

# data source configuration
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 10,
    'pool_timeout': 20,
    'pool_recycle': -1,
    'max_overflow': 0,
}

# English interface setting
LANGUAGES = {
    'en': {'flag': 'us', 'name': 'English'},
}
# set default language to English
BABEL_DEFAULT_LOCALE = 'en'
BABEL_DEFAULT_TIMEZONE = 'UTC'
