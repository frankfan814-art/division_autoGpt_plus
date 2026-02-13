"""应用配置。"""

import os
import warnings
from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "AI 长篇玄幻小说创作系统"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "dev"
    APP_PORT: int = 8000
    DEBUG: bool = True

    # 数据库
    # 安全修复: 移除默认密码，强制通过环境变量设置
    DB_HOST: str = "localhost"
    DB_PORT: int = 5433
    DB_NAME: str = "novel_ai"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""  # 安全修复: 移除硬编码默认密码

    @property
    def DATABASE_URL(self) -> str:
        # 使用 127.0.0.1 而不是 localhost，强制使用 IPv4
        # 这有助于避免 greenlet_spawn 在事件循环切换时的连接问题
        host = "127.0.0.1" if self.DB_HOST == "localhost" else self.DB_HOST
        return (
            "postgresql+asyncpg://"
            f"{self.DB_USER}:{self.DB_PASSWORD}@{host}:{self.DB_PORT}/{self.DB_NAME}"
        )

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    DASHSCOPE_API_KEY: str = ""
    LLM_DEFAULT_MODEL: str = "qwen-plus"
    LLM_FALLBACK_MODEL: str = "qwen-flash"
    LLM_CREATIVE_MODEL: str = "qwen3-max"

    # Embedding
    EMBEDDING_MODEL: str = "text-embedding-v4"
    EMBEDDING_DIMENSIONS: int = 1024

    # 成本控制
    COST_BUDGET_PER_CHAPTER: float = 0.5
    COST_BUDGET_DAILY: float = 100.0

    # JWT
    # 安全修复: 移除默认 JWT 密钥，强制通过环境变量设置
    JWT_SECRET: str = ""  # 必须通过环境变量设置
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # CORS 配置
    # 安全修复: 支持配置允许的域名，生产环境禁止 "*"
    CORS_ORIGINS: str = ""  # 逗号分隔的允许域名列表，如: "https://example.com,https://api.example.com"
    CORS_ALLOW_ALL: bool = False  # 仅开发环境可设为 True

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """验证 JWT 密钥在生产环境中必须设置。"""
        app_env = os.getenv("APP_ENV", "dev")
        if not v:
            if app_env in ("prod", "production", "staging"):
                raise ValueError(
                    "JWT_SECRET 环境变量在生产环境必须设置！"
                    "请设置一个强随机密钥，例如: openssl rand -hex 32"
                )
            # 开发环境给出警告
            warnings.warn(
                "JWT_SECRET 未设置，使用不安全的默认值。"
                "生产环境请务必设置 JWT_SECRET 环境变量！",
                UserWarning,
            )
            # 开发环境使用默认值
            return "dev-insecure-jwt-secret-change-in-production"
        return v

    @field_validator("DB_PASSWORD")
    @classmethod
    def validate_db_password(cls, v: str) -> str:
        """验证数据库密码在生产环境中必须设置。"""
        app_env = os.getenv("APP_ENV", "dev")
        if not v:
            if app_env in ("prod", "production", "staging"):
                raise ValueError(
                    "DB_PASSWORD 环境变量在生产环境必须设置！"
                    "请通过环境变量设置数据库密码。"
                )
            # 开发环境给出警告
            warnings.warn(
                "DB_PASSWORD 未设置，数据库连接可能失败。"
                "生产环境请务必设置 DB_PASSWORD 环境变量！",
                UserWarning,
            )
        return v

    # 引擎
    MAX_REWRITE_COUNT: int = 3
    PARALLEL_PIPELINE_DEPTH: int = 3

    # RAG 指标告警阈值
    RAG_ALERT_MIN_REQUESTS: int = 20
    RAG_ALERT_ERROR_RATE: float = 0.1
    RAG_ALERT_EMPTY_RATE: float = 0.2
    RAG_ALERT_FALLBACK_RATE: float = 0.2
    RAG_ALERT_AVG_LATENCY_MS: float = 200.0

    # Celery Worker 配置
    CELERY_WORKER_DEFAULT_COUNT: int = 4  # 默认 worker 数量
    CELERY_INSPECT_TIMEOUT: int = 2  # worker 检查超时时间（秒）

    # 质量审核配置 (M14 引擎)
    QUALITY_THRESHOLD: float = 0.75  # 总分阈值，低于此值需要重写
    CONFLICT_THRESHOLD: float = 0.01  # 冲突率阈值（1%），超过此值需要重写

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "populate_by_name": True,
        "extra": "ignore",
    }


settings = Settings()
