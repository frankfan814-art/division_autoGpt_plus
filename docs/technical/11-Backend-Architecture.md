# 11 后端工程架构

> **版本**: 1.0.0
> **最后更新**: 2026-02-07
> **相关文档**: [01-Architecture](./01-Architecture.md) | [Multi-Agent-Architecture](../architecture/Multi-Agent-Architecture.md) | [10-Database-Design](./10-Database-Design.md)

---

## 目录

- [1. 技术栈](#1-技术栈)
- [2. 项目目录结构](#2-项目目录结构)
- [3. 分层架构](#3-分层架构)
- [4. FastAPI 应用结构](#4-fastapi-应用结构)
- [5. 引擎层设计](#5-引擎层设计)
- [6. 编码规范](#6-编码规范)
- [7. 依赖管理](#7-依赖管理)
- [8. 错误处理](#8-错误处理)
- [9. 配置管理](#9-配置管理)

---

## 1. 技术栈

| 层级 | 技术 | 版本 | 用途 |
|------|------|------|------|
| **语言** | Python | 3.11+ | 主开发语言 |
| **Web 框架** | FastAPI | 0.110+ | HTTP API + WebSocket + SSE |
| **ORM** | SQLAlchemy 2.0 | async | 数据库访问 |
| **迁移** | Alembic | 1.13+ | 数据库 Schema 迁移 |
| **任务队列** | Celery + Redis | 5.3+ | 异步引擎任务执行 |
| **LLM SDK** | OpenAI Python SDK | 1.x | 调用阿里云百炼（兼容 OpenAI 协议） |
| **模板引擎** | Jinja2 | 3.1+ | Prompt 模板渲染 |
| **向量** | pgvector (asyncpg) | 0.3+ | 向量存储 & 检索 |
| **缓存** | redis-py (async) | 5.0+ | Redis 缓存客户端 |
| **校验** | Pydantic | 2.x | 数据校验 & 序列化 |
| **测试** | pytest + pytest-asyncio | 8.x | 单元 & 集成测试 |
| **代码质量** | ruff + mypy | latest | Lint + 类型检查 |

---

## 2. 项目目录结构

```
src/
├── main.py                          # FastAPI 入口（app factory）
├── config.py                        # 配置管理（Pydantic Settings）
├── dependencies.py                  # FastAPI 依赖注入
│
├── api/                             # HTTP API 层（Router）
│   ├── __init__.py
│   ├── v1/
│   │   ├── __init__.py
│   │   ├── router.py                # 汇总所有 v1 路由
│   │   ├── projects.py              # /projects CRUD
│   │   ├── chapters.py              # /projects/{id}/chapters
│   │   ├── characters.py            # /projects/{id}/characters
│   │   ├── engines.py               # /projects/{id}/engines/{engineId}/execute
│   │   ├── traces.py                # /projects/{id}/traces
│   │   ├── prompts.py               # /projects/{id}/prompt-templates
│   │   ├── quality.py               # /projects/{id}/quality
│   │   ├── settings.py              # /projects/{id}/settings (M01-M07)
│   │   ├── timeline.py              # /projects/{id}/timeline
│   │   ├── foreshadowing.py         # /projects/{id}/foreshadowing
│   │   ├── export.py                # /projects/{id}/export
│   │   ├── auth.py                  # /auth (login/register/refresh)
│   │   └── admin.py                 # /admin (用户管理)
│   └── middleware/
│       ├── __init__.py
│       ├── auth.py                  # JWT 认证中间件
│       ├── cors.py                  # CORS 配置
│       ├── rate_limit.py            # 限流中间件
│       └── error_handler.py         # 全局异常处理
│
├── engines/                         # 引擎层（核心业务逻辑）
│   ├── __init__.py
│   ├── base.py                      # BaseEngine 抽象基类
│   ├── registry.py                  # EngineRegistry 引擎注册表
│   ├── orchestrator.py              # Orchestrator 编排器
│   ├── task.py                      # EngineTask / EngineResult 模型
│   │
│   ├── foundation/                  # 基础设定引擎（M01-M07）
│   │   ├── __init__.py
│   │   ├── m01_project_positioning.py
│   │   ├── m02_story_theme.py
│   │   ├── m03_world_rules.py
│   │   ├── m04_cultivation_system.py
│   │   ├── m05_golden_finger.py
│   │   ├── m06_artifacts.py
│   │   └── m07_faction.py
│   │
│   ├── planning/                    # 规划引擎（M08-M12）
│   │   ├── __init__.py
│   │   ├── m08_timeline.py
│   │   ├── m09_volume_structure.py
│   │   ├── m09a_overall_outline.py
│   │   ├── m10_character_state.py
│   │   ├── m11_foreshadowing.py
│   │   └── m12_chapter_spec.py
│   │
│   └── generation/                  # 生成引擎（M13-M14）
│       ├── __init__.py
│       ├── m13_chapter_generation.py
│       ├── m14_quality_review.py
│       └── pipeline.py              # 章节生成管道（M12→M13→M14→M10 回写）
│
├── prompts/                         # Prompt 模板层
│   ├── _base/                       # 通用角色/格式/约束模板
│   │   ├── system_role.jinja2
│   │   ├── output_format.jinja2
│   │   ├── restrictions.jinja2
│   │   └── quality_standards.jinja2
│   ├── foundation/                  # M01-M07 模板
│   ├── planning/                    # M08-M12 模板
│   ├── generation/                  # M13-M14 模板
│   ├── shared/                      # 共享子模板
│   ├── few_shot/                    # Few-Shot 样例
│   ├── builder.py                   # PromptBuilder 类
│   └── token_counter.py             # TokenCounter 工具
│
├── rag/                             # RAG 检索层
│   ├── __init__.py
│   ├── retrieval.py                 # RetrievalCoordinator
│   ├── chunker.py                   # SettingChunker / FactChunker / ChapterChunker
│   ├── embedding.py                 # EmbeddingService（调用 text-embedding-v4）
│   ├── index_manager.py             # IndexManager
│   └── fact_decay.py                # FactDecayManager
│
├── models/                          # SQLAlchemy ORM 模型
│   ├── __init__.py
│   ├── base.py                      # Base, TimestampMixin, SoftDeleteMixin
│   ├── user.py
│   ├── project.py
│   ├── character.py
│   ├── chapter.py
│   ├── fact.py
│   ├── foreshadowing.py
│   ├── timeline.py
│   ├── volume.py
│   ├── engine_setting.py
│   ├── engine_trace.py
│   ├── quality_report.py
│   └── prompt_template.py
│
├── schemas/                         # Pydantic 数据校验模型
│   ├── __init__.py
│   ├── base.py                      # BaseResponse, PaginatedResponse
│   ├── auth.py                      # LoginRequest, TokenResponse
│   ├── project.py                   # ProjectCreate, ProjectUpdate, ProjectDetail
│   ├── chapter.py                   # ChapterSpec, ChapterContent
│   ├── character.py
│   ├── engine.py                    # EngineExecuteRequest, EngineTraceResponse
│   ├── quality.py
│   └── prompt.py                    # PromptTemplateRequest, PromptTemplateResponse
│
├── services/                        # 业务服务层
│   ├── __init__.py
│   ├── project_service.py
│   ├── chapter_service.py
│   ├── character_service.py
│   ├── engine_service.py            # 引擎执行 + Trace 记录
│   ├── quality_service.py
│   ├── prompt_service.py            # Prompt 模板管理
│   ├── export_service.py
│   ├── auth_service.py
│   └── llm_client.py               # LLM 调用封装（阿里云百炼）
│
├── db/                              # 数据库连接与会话
│   ├── __init__.py
│   ├── session.py                   # async_session_factory
│   └── redis.py                     # Redis 连接池
│
├── migrations/                      # Alembic 迁移
│   ├── alembic.ini
│   ├── env.py
│   └── versions/
│
├── validators/                      # 规则引擎（M14 使用）
│   ├── __init__.py
│   ├── hard_validator.py            # HardValidator（SQL 规则引擎）
│   ├── consistency_checker.py       # LLM ConsistencyChecker
│   └── rules/                       # 冲突规则定义
│       ├── cr001_realm_regression.py
│       ├── cr002_dead_character.py
│       ├── cr003_location_plausibility.py
│       ├── cr004_unlearned_technique.py
│       ├── cr005_consumed_item.py
│       └── cr006_timeline_conflict.py
│
├── workers/                         # Celery 异步任务
│   ├── __init__.py
│   ├── celery_app.py                # Celery 实例
│   ├── engine_tasks.py              # 引擎执行任务
│   └── export_tasks.py              # 导出任务
│
└── utils/                           # 通用工具
    ├── __init__.py
    ├── logger.py                    # 日志配置（含 traceId）
    ├── cost_tracker.py              # 成本追踪器
    ├── retry.py                     # 重试装饰器
    └── security.py                  # JWT, 密码哈希
```

---

## 3. 分层架构

```
┌─────────────────────────────────────────────┐
│  API Layer (FastAPI Routers)                │  ← HTTP 请求处理、参数校验
│  api/v1/*.py                                │
├─────────────────────────────────────────────┤
│  Service Layer                              │  ← 业务逻辑编排
│  services/*.py                              │
├─────────────────────────────────────────────┤
│  Engine Layer                               │  ← 引擎核心逻辑
│  engines/**/*.py                            │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │ Prompt   │ │  RAG     │ │ Validator│   │
│  │ Builder  │ │ Retrieval│ │ Rules    │   │
│  └──────────┘ └──────────┘ └──────────┘   │
├─────────────────────────────────────────────┤
│  Data Layer                                 │  ← 数据访问
│  models/*.py (ORM) + db/ (Session/Redis)    │
└─────────────────────────────────────────────┘
```

**数据流向**：

```
Request → Router → Service → Engine → PromptBuilder → LLM Client
                                    → RAG Retrieval
                                    → Validator
                        → ORM Model → PostgreSQL
                        → Redis Cache
```

---

## 4. FastAPI 应用结构

### 4.1 App Factory

```python
# src/main.py
from fastapi import FastAPI
from contextlib import asynccontextmanager

from src.config import settings
from src.api.v1.router import api_v1_router
from src.api.middleware.cors import setup_cors
from src.api.middleware.error_handler import setup_error_handlers
from src.db.session import init_db, close_db
from src.db.redis import init_redis, close_redis
from src.engines.registry import EngineRegistry

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    await init_db()
    await init_redis()
    EngineRegistry.discover_and_register()
    yield
    # 关闭时
    await close_db()
    await close_redis()

def create_app() -> FastAPI:
    app = FastAPI(
        title="AI 长篇小说创作系统",
        version="0.1.0",
        lifespan=lifespan,
    )
    setup_cors(app)
    setup_error_handlers(app)
    app.include_router(api_v1_router, prefix="/api/v1")
    return app

app = create_app()
```

### 4.2 依赖注入

```python
# src/dependencies.py
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_session
from src.services.auth_service import get_current_user

async def get_db() -> AsyncSession:
    async with get_session() as session:
        yield session

async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取项目并验证权限"""
    project = await db.get(Project, project_id)
    if not project or project.deleted_at:
        raise HTTPException(404, "Project not found")
    if project.owner_id != user.id and user.role != "admin":
        raise HTTPException(403, "Permission denied")
    return project
```

### 4.3 Router 示例

```python
# src/api/v1/engines.py
from fastapi import APIRouter, Depends
from src.schemas.engine import EngineExecuteRequest, EngineTraceResponse
from src.services.engine_service import EngineService

router = APIRouter(prefix="/projects/{project_id}/engines", tags=["engines"])

@router.post("/{engine_id}/execute")
async def execute_engine(
    project_id: UUID,
    engine_id: str,
    request: EngineExecuteRequest,
    service: EngineService = Depends(),
):
    """执行引擎（支持自定义 Prompt）"""
    task_id = await service.execute(project_id, engine_id, request)
    return {"taskId": task_id}

@router.get("/{engine_id}/stream")
async def engine_stream(
    project_id: UUID,
    engine_id: str,
    service: EngineService = Depends(),
):
    """SSE 引擎执行流"""
    return EventSourceResponse(service.stream(project_id, engine_id))

@router.get("/summary")
async def engines_summary(
    project_id: UUID,
    service: EngineService = Depends(),
):
    """获取所有引擎最新状态（P-20 总览页）"""
    return await service.get_summary(project_id)
```

---

## 5. 引擎层设计

### 5.1 BaseEngine 抽象基类

```python
# src/engines/base.py
from abc import ABC, abstractmethod
from src.engines.task import EngineTask, EngineResult
from src.prompts.builder import PromptBuilder
from src.services.llm_client import LLMClient

class BaseEngine(ABC):
    """所有引擎的抽象基类"""

    engine_id: str                  # 引擎标识符
    engine_name: str                # 显示名称
    default_model: str              # 默认模型
    default_temperature: float      # 默认 Temperature
    max_tokens: int                 # 默认最大输出 Token
    template_name: str              # Jinja2 模板文件名

    def __init__(self, llm_client: LLMClient, prompt_builder: PromptBuilder):
        self.llm = llm_client
        self.prompt_builder = prompt_builder

    async def execute(self, task: EngineTask) -> EngineResult:
        """统一执行流程"""
        try:
            # 1. 组装 Prompt
            prompt = await self.build_prompt(task)
            # 2. 调用 LLM
            raw_output = await self.llm.chat(
                messages=prompt.messages,
                model=task.model_config.get("model", self.default_model),
                temperature=task.model_config.get("temperature", self.default_temperature),
                max_tokens=task.model_config.get("max_tokens", self.max_tokens),
            )
            # 3. 解析输出
            parsed = await self.parse_output(raw_output)
            # 4. 后处理
            result = await self.post_process(parsed, task)
            return EngineResult(success=True, output=result, raw=raw_output)
        except Exception as e:
            return EngineResult(success=False, error=str(e))

    @abstractmethod
    async def build_prompt(self, task: EngineTask) -> PromptResult:
        """子类实现：组装三层 Prompt"""
        ...

    @abstractmethod
    async def parse_output(self, raw: str) -> dict:
        """子类实现：解析 LLM 输出为结构化数据"""
        ...

    async def post_process(self, parsed: dict, task: EngineTask) -> dict:
        """可选覆盖：后处理逻辑"""
        return parsed
```

### 5.2 LLM Client（阿里云百炼）

```python
# src/services/llm_client.py
from openai import AsyncOpenAI
from src.config import settings

class LLMClient:
    """封装阿里云百炼 API（兼容 OpenAI 协议）"""

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

    async def chat(
        self,
        messages: list[dict],
        model: str = "qwen-plus",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict | None = None,
        stream: bool = False,
    ):
        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            params["response_format"] = response_format

        if stream:
            return await self.client.chat.completions.create(**params, stream=True)

        response = await self.client.chat.completions.create(**params)
        return response

    async def embed(self, texts: list[str], model: str = "text-embedding-v4"):
        """文本向量化"""
        response = await self.client.embeddings.create(
            model=model,
            input=texts,
            dimensions=1024,
        )
        return [item.embedding for item in response.data]
```

---

## 6. 编码规范

### 6.1 命名规范

| 类别 | 规范 | 示例 |
|------|------|------|
| 文件名 | snake_case | `chapter_service.py` |
| 类名 | PascalCase | `ChapterService` |
| 函数/方法 | snake_case | `get_chapter_content()` |
| 常量 | UPPER_SNAKE | `MAX_REWRITE_COUNT = 3` |
| 路由路径 | kebab-case | `/prompt-templates/{engineId}` |
| JSON 字段 | camelCase（前端）/ snake_case（内部） | 序列化时自动转换 |

### 6.2 Pydantic Model 规范

```python
# 所有 API 响应使用统一包装
class BaseResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    message: str = ""

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
```

### 6.3 异步优先

```python
# ✅ 正确：使用 async/await
async def get_character_state(db: AsyncSession, char_id: UUID) -> CharacterState:
    result = await db.execute(
        select(CharacterState)
        .where(CharacterState.character_id == char_id)
        .order_by(CharacterState.chapter_number.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()

# ❌ 错误：在 async 上下文中使用同步 IO
def get_character_state(db: Session, char_id: UUID):  # 阻塞！
    return db.query(CharacterState).filter_by(character_id=char_id).first()
```

---

## 7. 依赖管理

### 7.1 pyproject.toml

```toml
[project]
name = "division-autogpt-plus"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "fastapi>=0.110.0",
    "uvicorn[standard]>=0.27.0",
    "sqlalchemy[asyncio]>=2.0.25",
    "asyncpg>=0.29.0",
    "alembic>=1.13.0",
    "pydantic>=2.6.0",
    "pydantic-settings>=2.1.0",
    "openai>=1.12.0",
    "redis>=5.0.0",
    "celery>=5.3.0",
    "jinja2>=3.1.3",
    "pgvector>=0.3.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "sse-starlette>=2.0.0",
    "httpx>=0.27.0",
    "tiktoken>=0.6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
    "pre-commit>=3.6.0",
]
```

### 7.2 Python 虚拟环境

```bash
# 使用 uv（推荐）或 pip
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -e ".[dev]"
```

---

## 8. 错误处理

### 8.1 统一异常类

```python
# src/api/middleware/error_handler.py
class AppError(Exception):
    def __init__(self, code: int, message: str, details: dict = None):
        self.code = code
        self.message = message
        self.details = details or {}

class EngineError(AppError):
    """引擎执行错误"""
    pass

class ValidationError(AppError):
    """数据校验错误"""
    pass

# 错误码定义（与 03-API.md 对齐）
# 4001 = 输入校验失败
# 4002 = 引擎依赖未满足
# 4003 = 认证失败
# 4004 = 资源不存在
# 5001 = LLM 调用失败
# 5002 = LLM 输出解析失败
# 5003 = 规则引擎 critical 冲突
# 6001 = 超出预算
```

### 8.2 全局异常处理

```python
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.code // 1000 * 100,  # 4001 → 400, 5001 → 500
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        }
    )
```

---

## 9. 配置管理

### 9.1 Pydantic Settings

```python
# src/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 应用
    APP_ENV: str = "dev"                               # dev / staging / prod
    APP_PORT: int = 8000
    DEBUG: bool = True

    # 数据库（阿里云 RDS PostgreSQL）
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "novel_ai"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # Redis（阿里云 Tair）
    REDIS_URL: str = "redis://localhost:6379/0"

    # 阿里云百炼
    DASHSCOPE_API_KEY: str = ""
    LLM_DEFAULT_MODEL: str = "qwen-plus"
    LLM_FALLBACK_MODEL: str = "qwen-flash"
    LLM_CREATIVE_MODEL: str = "qwen3-max"

    # Embedding
    EMBEDDING_MODEL: str = "text-embedding-v4"
    EMBEDDING_DIMENSIONS: int = 1024

    # 成本控制
    COST_BUDGET_PER_CHAPTER: float = 0.5               # 元/章
    COST_BUDGET_DAILY: float = 100.0                    # 元/天

    # JWT
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # 引擎
    MAX_REWRITE_COUNT: int = 3
    PARALLEL_PIPELINE_DEPTH: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

settings = Settings()
```

### 9.2 环境变量文件

```bash
# .env.example
APP_ENV=dev
DB_HOST=localhost
DB_PORT=5432
DB_NAME=novel_ai
DB_USER=postgres
DB_PASSWORD=your_password
REDIS_URL=redis://localhost:6379/0
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx
JWT_SECRET=your-jwt-secret-change-in-production
```
