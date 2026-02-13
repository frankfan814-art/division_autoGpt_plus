"""应用入口。"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from src.api.middleware.cors import setup_cors
from src.api.middleware.error_handler import setup_error_handlers, setup_middleware
from src.api.v1.router import api_v1_router
from src.config import settings
from src.db.session import init_db, close_db
from src.db.redis import init_redis, close_redis
from src.utils.logger import setup_logging


# OpenAPI 配置常量
API_LICENSE_INFO = {
    "name": "Proprietary",
    "url": "https://github.com/your-org/novel-ai/blob/main/LICENSE",
}

API_CONTACT_INFO = {
    "name": "Novel AI Team",
    "email": "support@novel-ai.example.com",
}

API_TAGS_METADATA = [
    {
        "name": "auth",
        "description": "用户认证相关接口，包括登录、注册、Token 刷新等。",
    },
    {
        "name": "projects",
        "description": """
**项目管理接口**

用于创建、查询、更新和删除小说项目。每个项目代表一个独立的小说创作任务。

## 主要功能
- 创建新项目并初始化基础设定
- 查询项目列表和详情
- 更新项目配置
- 删除项目（软删除）
- 检查项目整体一致性
        """,
    },
    {
        "name": "engines",
        "description": """
**引擎管理接口**

系统包含 14 个核心引擎，采用责任链模式协同工作。

## 引擎分类
- **M01-M07**: 基础设定层（世界观构建）
- **M08-M12**: 规划层（剧情规划）
- **M13-M14**: 生成层（内容生成与质量审核）

## 主要功能
- 查询所有可用引擎列表
- 获取引擎详细信息和依赖关系
- 执行单个引擎
- 获取项目所有引擎的执行状态摘要
        """,
    },
    {
        "name": "chapters",
        "description": """
**章节管理接口**

管理小说章节的完整生命周期。

## 主要功能
- 章节列表查询（支持分页）
- 章节详情查看
- 章节内容编辑和更新
- 章节版本历史管理
- 章节导出（JSON/Markdown/Text）
- 章节删除（软删除）
        """,
    },
    {
        "name": "characters",
        "description": "角色管理接口，包括角色的创建、查询、更新和关系管理。",
    },
    {
        "name": "quality",
        "description": """
**质量审核接口**

基于双轨校验机制（规则引擎 + LLM 语义检查）进行内容质量审核。

## 主要功能
- 创建质量审核任务
- 查询质量报告
- 获取质量统计
- 一致性冲突查询
        """,
    },
    {
        "name": "pipeline",
        "description": """
**流水线接口**

管理引擎流水线的批量执行。

## 主要功能
- 执行完整流水线（M01-M14）
- 执行部分流水线（指定起止引擎）
- 流水线执行状态查询
- 流水线任务取消
        """,
    },
    {
        "name": "traces",
        "description": "执行追踪接口，用于查看引擎执行的详细日志和性能指标。",
    },
    {
        "name": "m01",
        "description": "M01 项目定位与约束定义引擎接口。",
    },
    {
        "name": "m02",
        "description": "M02 故事母题与冲突引擎接口。",
    },
    {
        "name": "m03",
        "description": "M03 世界观底层规则生成器接口。",
    },
    {
        "name": "m04",
        "description": "M04 修炼体系生成器接口。",
    },
    {
        "name": "m05",
        "description": "M05 金手指系统生成器接口。",
    },
    {
        "name": "m06",
        "description": "M06 功法与法宝体系生成器接口。",
    },
    {
        "name": "m07",
        "description": "M07 势力结构与社会架构生成器接口。",
    },
    {
        "name": "m08",
        "description": "M08 主线时间轴生成器接口。",
    },
    {
        "name": "m09",
        "description": "M09 分卷结构生成器接口。",
    },
    {
        "name": "m10",
        "description": "M10 人物状态机生成器接口。",
    },
    {
        "name": "m11",
        "description": "M11 伏笔埋设与回收系统接口。",
    },
    {
        "name": "m12",
        "description": "M12 章节规格定义引擎接口。",
    },
    {
        "name": "m13",
        "description": """
**M13 章节内容生成引擎**

核心生成引擎，基于章节规格生成完整的章节内容。

## 生成流程
1. 获取章节规格（M12 输出）
2. 检索相关记忆（RAG）
3. 构建 Prompt（Jinja2 模板）
4. 调用 LLM 生成内容
5. 后处理（格式化、元数据提取）
        """,
    },
    {
        "name": "m14",
        "description": """
**M14 质量审核与迭代修正系统**

基于双轨校验机制进行质量审核和迭代优化。

## 质量标准
- 剧情连贯性
- 角色行为一致性
- 世界观规则符合度
- 文字表达质量

## 审核流程
1. 硬校验（SQL 规则引擎）
2. 软校验（LLM 语义检查）
3. 质量打分
4. 决定是否重写（最多 3 次）
        """,
    },
    {
        "name": "rag",
        "description": "RAG 检索接口，用于向量检索和记忆查询。",
    },
    {
        "name": "metrics",
        "description": "系统指标接口，用于查询性能指标和告警信息。",
    },
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    """应用生命周期管理。"""
    # 启动时初始化
    setup_logging()
    print(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    await init_db()
    await init_redis()
    yield
    # 关闭时清理
    await close_redis()
    await close_db()
    print("👋 Shutting down...")


def custom_openapi():
    """自定义 OpenAPI schema。"""
    if not settings.DEBUG:
        return None

    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="""
# AI 长篇玄幻小说创作系统 API

## 概述

基于 Multi-Agent 架构的长篇内容生成系统，目标规模 2000 章 × 3000 字 ≈ 600 万字。

## 架构特点

- **Multi-Agent 引擎系统**: 14 个核心引擎，采用责任链模式协同工作
- **双轨校验机制**: 规则引擎 + LLM 语义检查，确保内容质量
- **RAG 记忆系统**: 三级记忆架构，保证长期一致性
- **分布式追踪**: 完整的执行链路追踪和性能监控

## 认证方式

API 使用 Bearer Token 认证。请在请求头中添加：

```
Authorization: Bearer <your_token>
```

## 错误处理

所有错误响应遵循统一格式：

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": {}
  },
  "requestId": "trace_id"
}
```

## 限流规则

- 认证用户: 100 请求/分钟
- 未认证用户: 20 请求/分钟

## 成本控制

- 单章生成成本上限: $0.5
- 日成本预算上限: $100

## 文档

- [技术文档](https://github.com/your-org/novel-ai/docs)
- [API 参考手册](https://github.com/your-org/novel-ai/api-reference)
        """,
        routes=app.routes,
        tags=API_TAGS_METADATA,
    )

    # 添加服务器配置
    openapi_schema["servers"] = [
        {
            "url": "http://localhost:8000",
            "description": "本地开发环境",
        },
        {
            "url": "https://api-staging.novel-ai.example.com",
            "description": "测试环境",
        },
        {
            "url": "https://api.novel-ai.example.com",
            "description": "生产环境",
        },
    ]

    # 添加许可证和联系信息
    openapi_schema["info"]["license"] = API_LICENSE_INFO
    openapi_schema["info"]["contact"] = API_CONTACT_INFO

    # 添加安全方案
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "使用 JWT Token 进行认证",
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]

    return openapi_schema


def create_app() -> FastAPI:
    """创建 FastAPI 应用。"""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        lifespan=lifespan,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
    )
    app.openapi = custom_openapi

    # 设置中间件
    setup_middleware(app)

    # 设置错误处理
    setup_error_handlers(app)

    # 设置 CORS
    setup_cors(app)

    # 注册路由
    app.include_router(api_v1_router, prefix="/api/v1")

    # 健康检查（根路径，兼容旧版）
    @app.get("/health")
    async def health_check():
        """健康检查端点（根路径）。"""
        return {"status": "healthy", "version": settings.APP_VERSION}

    # 健康检查（API v1 路径，符合文档规范）
    @app.get("/api/v1/health")
    async def health_check_v1():
        """健康检查端点（API v1 路径）。"""
        return {"status": "healthy", "version": settings.APP_VERSION}

    return app


app = create_app()
