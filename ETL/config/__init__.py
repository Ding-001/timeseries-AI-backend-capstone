"""配置模块"""

from .settings import settings
from .database import database_config

__all__ = [
    "settings",
    "database_config"
]