"""CORS 配置。

安全修复:
- 从配置读取允许的域名列表
- 生产环境禁止 "*"
- 支持环境变量配置
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings

logger = logging.getLogger(__name__)


def setup_cors(app: FastAPI) -> None:
    """
    配置 CORS 中间件。

    安全策略:
    - 开发环境: 允许 CORS_ALLOW_ALL=True 时使用 "*"
    - 生产环境: 必须通过 CORS_ORIGINS 指定允许的域名
    - 如果 CORS_ORIGINS 为空且 CORS_ALLOW_ALL=False，只允许同源请求
    """
    # 解析允许的域名列表
    allowed_origins: list[str] = []

    if settings.CORS_ALLOW_ALL:
        # 仅在开发环境允许 CORS_ALLOW_ALL
        if settings.APP_ENV in ("dev", "development"):
            allowed_origins = ["*"]
            logger.warning(
                "CORS 配置为允许所有来源 (*)，这仅应在开发环境使用！"
                "生产环境请设置 CORS_ORIGINS 环境变量。"
            )
        else:
            # 生产环境禁止使用 "*"
            raise ValueError(
                "生产环境禁止设置 CORS_ALLOW_ALL=True！"
                "请通过 CORS_ORIGINS 环境变量指定允许的域名，"
                "例如: CORS_ORIGINS=https://example.com,https://api.example.com"
            )
    elif settings.CORS_ORIGINS:
        # 从配置解析域名列表
        allowed_origins = [
            origin.strip()
            for origin in settings.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
        logger.info(f"CORS 允许的域名: {allowed_origins}")
    else:
        # 未配置任何域名，记录警告
        if settings.APP_ENV in ("prod", "production", "staging"):
            logger.warning(
                "CORS_ORIGINS 未设置，将拒绝所有跨域请求。"
                "如需允许跨域，请设置 CORS_ORIGINS 环境变量。"
            )
        else:
            # 开发环境默认允许本地开发
            allowed_origins = [
                "http://localhost:3000",
                "http://localhost:5173",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
            ]
            logger.info(f"开发环境 CORS 默认域名: {allowed_origins}")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-API-Key",
            "X-Request-ID",
        ],
        expose_headers=[
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
        ],
    )
