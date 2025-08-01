"""
配置管理模块
支持环境变量和配置文件的统一管理
"""

import os
from typing import List, Optional
from pathlib import Path

try:
    from pydantic_settings import BaseSettings
    from pydantic import Field
except ImportError:
    # 兼容旧版本pydantic
    from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    """应用配置设置"""
    
    # 应用基础配置
    app_name: str = "DeepSeek IAQ Insight Analyzer"
    app_version: str = "1.0.0"
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8001, env="API_PORT")
    
    # 模型配置
    model_name: str = Field(default="llama2:7b", env="MODEL_NAME")
    ollama_host: str = Field(default="http://localhost:11434", env="OLLAMA_HOST")
    max_tokens: int = Field(default=4096, env="MAX_TOKENS")
    temperature: float = Field(default=0.3, env="TEMPERATURE")
    top_p: float = Field(default=0.9, env="TOP_P")
    
    # RAG 配置
    rag_enabled: bool = Field(default=True, env="RAG_ENABLED")
    chroma_host: str = Field(default="http://localhost:8002", env="CHROMA_HOST")
    embedding_model: str = Field(default="all-MiniLM-L6-v2", env="EMBEDDING_MODEL")
    rag_top_k: int = Field(default=8, env="RAG_TOP_K")
    rag_score_threshold: float = Field(default=0.6, env="RAG_SCORE_THRESHOLD")
    
    # 洞察引擎配置
    insight_mode: str = Field(default="enhanced", env="INSIGHT_MODE")
    surprise_level: str = Field(default="balanced", env="SURPRISE_LEVEL")
    insight_depth: str = Field(default="deep", env="INSIGHT_DEPTH")
    australian_context: bool = Field(default=True, env="AUSTRALIAN_CONTEXT")
    
    # CORS 配置
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://localhost:8000"],
        env="CORS_ORIGINS"
    )
    
    # 日志配置
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="./logs/deepseek-api.log", env="LOG_FILE")
    
    # 训练配置
    training_enabled: bool = Field(default=False, env="TRAINING_ENABLED")
    lora_r: int = Field(default=64, env="LORA_R")
    lora_alpha: int = Field(default=128, env="LORA_ALPHA")
    lora_dropout: float = Field(default=0.05, env="LORA_DROPOUT")
    batch_size: int = Field(default=2, env="BATCH_SIZE")
    learning_rate: float = Field(default=1e-4, env="LEARNING_RATE")
    
    # 性能配置
    max_concurrent_requests: int = Field(default=10, env="MAX_CONCURRENT_REQUESTS")
    request_timeout: int = Field(default=300, env="REQUEST_TIMEOUT")
    model_load_timeout: int = Field(default=600, env="MODEL_LOAD_TIMEOUT")
    
    # 缓存配置
    cache_enabled: bool = Field(default=True, env="CACHE_ENABLED")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL")
    
    # Redis配置
    redis_enabled: bool = Field(default=True, env="REDIS_ENABLED")
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    redis_max_connections: int = Field(default=10, env="REDIS_MAX_CONNECTIONS")
    
    # 记忆管理配置
    memory_enabled: bool = Field(default=True, env="MEMORY_ENABLED")
    memory_session_ttl: int = Field(default=7200, env="MEMORY_SESSION_TTL")  # 2小时
    memory_max_conversations: int = Field(default=50, env="MEMORY_MAX_CONVERSATIONS")
    memory_context_window: int = Field(default=10, env="MEMORY_CONTEXT_WINDOW")
    
    # 安全配置
    api_key_required: bool = Field(default=False, env="API_KEY_REQUIRED")
    api_key: Optional[str] = Field(default=None, env="API_KEY")
    
    # 文件路径配置
    models_dir: Path = Field(default=Path("./models"))
    logs_dir: Path = Field(default=Path("./logs"))
    rag_data_dir: Path = Field(default=Path("./rag"))
    training_data_dir: Path = Field(default=Path("./training/datasets"))
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 确保目录存在
        self.ensure_directories()
    
    def ensure_directories(self):
        """确保必要的目录存在"""
        directories = [
            self.models_dir,
            self.logs_dir,
            self.rag_data_dir,
            self.training_data_dir
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    @property
    def is_development(self) -> bool:
        """判断是否为开发环境"""
        return self.log_level.upper() == "DEBUG"
    
    @property
    def ollama_models_path(self) -> Path:
        """Ollama 模型存储路径"""
        return self.models_dir / "ollama"
    
    @property
    def qlora_adapters_path(self) -> Path:
        """QLoRA 适配器存储路径"""
        return self.models_dir / "adapters"
    
    @property
    def rag_knowledge_path(self) -> Path:
        """RAG 知识库路径"""
        return self.rag_data_dir / "knowledge_base"
    
    @property
    def insight_patterns_path(self) -> Path:
        """洞察模式库路径"""
        return self.rag_data_dir / "insight_patterns"

# 全局配置实例
settings = Settings()

# 洞察引擎专用配置
class InsightConfig:
    """洞察引擎配置"""
    
    # 惊喜程度配置
    SURPRISE_LEVELS = {
        "conservative": {"threshold": 0.3, "risk_factor": 0.2},
        "balanced": {"threshold": 0.5, "risk_factor": 0.4},
        "bold": {"threshold": 0.7, "risk_factor": 0.6}
    }
    
    # 洞察类型权重
    INSIGHT_TYPE_WEIGHTS = {
        "temporal_secrets": 0.25,
        "surprising_correlations": 0.30,
        "behavioral_inference": 0.20,
        "equipment_stories": 0.15,
        "economic_revelations": 0.10
    }
    
    # 澳洲建筑标准
    AUSTRALIAN_STANDARDS = {
        "temperature_comfort": {"min": 20, "max": 26, "optimal": 22},
        "co2_limits": {"good": 600, "acceptable": 800, "poor": 1000, "critical": 1500},
        "humidity_range": {"min": 40, "max": 70, "optimal": 50},
        "energy_benchmarks": {
            "office": {"excellent": 100, "good": 120, "average": 150, "poor": 200},
            "retail": {"excellent": 120, "good": 150, "average": 180, "poor": 220}
        }
    }
    
    # 业务影响系数
    BUSINESS_IMPACT_MULTIPLIERS = {
        "energy_cost": 0.15,  # AUD per kWh
        "productivity_loss": 50,  # AUD per person per day
        "maintenance_cost": 150,  # AUD per incident
        "comfort_complaint": 25   # AUD per complaint
    }

insight_config = InsightConfig()