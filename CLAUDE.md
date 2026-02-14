# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

**AI 长篇玄幻小说创作系统** - 基于 Multi-Agent 架构的长篇内容生成系统，目标规模 2000 章 × 3000 字 ≈ 600 万字。

项目采用 FastAPI + SQLAlchemy 2.0 (async) + 阿里云百炼 API 技术栈，使用责任链模式的引擎系统实现小说创作的自动化。

---

## 常用开发命令

### 环境配置

```bash
# 使用 uv 创建虚拟环境（推荐）
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -e ".[dev]"

# 或使用传统 pip
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 代码质量检查

```bash
# 代码规范检查
ruff check src

# 自动修复 ruff 问题
ruff check --fix src

# 类型检查
mypy src
```

### 测试命令

```bash
# 运行全部测试
pytest

# 带覆盖率报告
pytest --cov=src --cov-report=html

# 运行单个测试文件
pytest tests/modules/chapter_generation/test_xxx.py

# 运行特定测试用例（支持名称匹配）
pytest tests/modules/chapter_generation/test_xxx.py -k "case_name"

# 运行某类测试（按目录）
pytest tests/modules/chapter_spec/unit/
pytest tests/modules/quality_review/integration/

# 性能基准测试
pytest tests/modules/chapter_spec/ -k benchmark --benchmark-only
```

### 全量测试命令

```bash
# 运行 Agent Teams 全量测试（推荐）
python tests/full_stack/run_full_test.py

# 单独运行各 Agent 测试
pytest tests/full_stack/test_01_database.py -v    # Database Agent
pytest tests/full_stack/test_02_backend_api.py -v # Backend API Agent
pytest tests/full_stack/test_03_engines.py -v     # Engine Agent (真实 LLM)
pytest tests/full_stack/test_04_frontend.py -v    # Frontend Agent

# 查看测试报告
ls tests/full_stack/reports/
cat tests/full_stack/reports/full_test_report_*.json | jq .
```

### 容器化命令（Docker Compose）

```bash
# 启动所有服务
docker compose up -d

# 查看服务日志
docker compose logs -f backend

# 数据库迁移
docker compose exec backend alembic upgrade head

# 重建并启动后端服务
docker compose up -d --build backend

# 仅启动开发依赖（数据库 + Redis）
docker compose up -d postgres redis
```

### 数据库迁移（Alembic）

```bash
# 生成迁移文件（自动检测模型变更）
alembic revision --autogenerate -m "描述变更内容"

# 执行迁移（升级到最新版本）
alembic upgrade head

# 回退到上一版本
alembic downgrade -1

# 查看当前迁移状态
alembic current

# 查看迁移历史
alembic history
```

### 运行应用

```bash
# 直接运行（开发模式）
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# 使用调试模式运行
python -m src.main
```

### 前端开发命令

```bash
cd frontend

# 安装依赖
pnpm install

# 开发模式运行
pnpm dev

# 构建生产版本
pnpm build

# 运行生产版本
pnpm start

# 代码检查
pnpm lint

# 运行单元测试（Vitest）
pnpm test

# 运行单元测试（单次执行）
pnpm test:run

# 运行测试并生成覆盖率报告
pnpm test:coverage

# 运行 E2E 测试（Playwright）
pnpm test:e2e
```

---

## 核心架构

### Multi-Agent 引擎系统

系统由 **14 个核心引擎** 组成，采用责任链模式。每个引擎都是独立的责任模块，通过 `BaseEngine` 抽象基类实现统一接口。

#### 引擎分层

**基础设定层 (M01-M07)** - 世界观构建
- `M01` 项目定位与约束定义
- `M02` 故事母题与冲突引擎
- `M03` 世界观底层规则生成器
- `M04` 修炼体系生成器
- `M05` 金手指系统生成器
- `M06` 功法与法宝体系生成器
- `M07` 势力结构与社会架构生成器

**规划层 (M08-M12)** - 剧情规划
- `M08` 主线时间轴生成器
- `M09` 分卷结构与模块划分生成器
- `M09a` 整体大纲（扩展模块，非独立引擎）
- `M10` 人物状态机生成器
- `M11` 伏笔埋设与回收系统
- `M12` 章节生成规格定义

**生成层 (M13-M14)** - 内容生成
- `M13` 章节内容生成引擎
- `M14` 质量审核与迭代修正系统

#### 章节生成流水线

```
M12 (章节规格) → M13 (内容生成) → M14 (质量审核) → M10 (状态回写)
                                    ↓
                              重写循环（最多3次）
```

### 分层架构

```
API Layer (FastAPI Routers)
    ↓
Service Layer (业务编排)
    ↓
Engine Layer (引擎核心逻辑)
    ├─ Prompt Builder (Jinja2 模板)
    ├─ RAG Retrieval (向量检索)
    └─ Validator Rules (双轨校验)
    ↓
Data Layer (ORM + Redis + PostgreSQL)
```

### 质量保证机制

- **双轨校验**：规则引擎 (`HardValidator`) + LLM 软校验 (`ConsistencyChecker`)
- **RAG 记忆系统**：三级记忆架构确保长期一致性
- **事实库**：维护关键事实确保连贯性

---

## 代码规范

### 命名规范

| 类别 | 规范 | 示例 |
|------|------|------|
| 文件名 | `snake_case.py` | `chapter_service.py` |
| 类名 | `PascalCase` | `ChapterService` |
| 函数/变量 | `snake_case` | `get_chapter_content()` |
| 常量 | `UPPER_SNAKE_CASE` | `MAX_REWRITE_COUNT = 3` |
| 路由路径 | `kebab-case` | `/prompt-templates/{engineId}` |
| JSON 字段 | 前端 `camelCase`，后端内部 `snake_case` | 序列化自动转换 |

### 异步编程

- **所有数据库与外部 I/O 必须使用 async**
- 禁止在 async 上下文中进行同步阻塞调用
- Redis、PostgreSQL、LLM 调用均走 async 客户端封装

### 错误处理

- 统一异常基类 `AppException`（位于 `src/core/exceptions.py:132`），别名 `AppError` 用于向后兼容
- API 层使用全局异常处理器（位于 `src/core/error_handler.py`）映射为统一 JSON 错误结构
- 错误码枚举 `ErrorCode` 定义见 `src/core/exceptions.py:7`

```python
# 核心错误类型（src/core/exceptions.py）
class AppException(Exception):
    code: ErrorCode      # 错误码枚举
    message: str         # 错误信息
    details: dict        # 详细信息

# 常用异常类
class EngineExecutionException(AppException)  # 引擎执行错误 (src/core/exceptions.py:193)
class BadRequestException(AppException)       # 请求参数错误 (src/core/exceptions.py:182)
class QualityCheckException(AppException)     # 质量检查错误 (src/core/exceptions.py:209)
class BudgetExceededError(AppException)       # 预算超限 (src/core/exceptions.py:265)

# 错误码规范（src/core/exceptions.py:ErrorCode）
# 1xxx = 认证相关（未授权、Token 过期等）
# 2xxx = 项目相关
# 3xxx = 引擎相关
# 4xxx = 章节相关
# 5xxx = 人物相关
# 6xxx = 质量审核相关
# 7xxx = RAG 相关
# 8xxx = 数据库相关
# 9xxx = 通用错误
```

---

## 核心架构概念

### 引擎基类选择

项目提供三个引擎基类，根据需求选择：

1. **BaseEngine** (`src/engines/base.py:15`) - 完整控制，需要自定义 Prompt 构建和输出解析
2. **SimpleEngine** (`src/engines/base.py:250`) - 简化版，只需设置 `template_name` 和实现 `get_template_variables`
3. **JSONOutputEngine** (`src/engines/base.py:293`) - 自动解析 JSON 输出，适合结构化数据生成

选择建议：
- 需要完整控制 Prompt 结构和输出解析 → BaseEngine
- 只需简单模板渲染 → SimpleEngine
- 输出必须是 JSON 格式 → JSONOutputEngine

### 引擎注册中心

`EngineRegistry` (`src/engines/registry.py:16`) 管理所有引擎的注册、发现和生命周期：

- 使用 `@register_engine` 装饰器自动注册引擎（`src/engines/registry.py:291`）
- 引擎按依赖顺序自动执行（拓扑排序）
- 单例模式管理引擎实例
- `get_execution_order()` 方法返回依赖拓扑排序后的执行顺序

### Prompt 三层结构

所有 Prompt 遵循三层结构：

```
1. System Layer (系统层)
   - 角色定义
   - 输出格式规范
   - 全局约束条件

2. Context Layer (上下文层)
   - 项目设定（M01-M07 输出）
   - 前置引擎结果
   - RAG 检索内容
   - 角色状态、伏笔等

3. Task Layer (任务层)
   - 具体任务描述
   - 输入参数
   - 本次执行的特定约束
```

`PromptBuilder` (`src/prompts/builder.py:54`) 使用 Jinja2 模板引擎支持三层 Prompt 结构。

### LLM 客户端

`LLMClient` (`src/services/llm_client.py:61`) 封装阿里云百炼 API（兼容 OpenAI 协议）：

- 自动重试机制（最多 3 次）
- 模型降级策略（qwen3-max → qwen-plus → qwen-flash）
- 支持流式和非流式输出
- 支持向量化（Embedding）

### 新增引擎步骤

```python
# 1. 在 src/engines/foundation/ 或 planning/ 或 generation/ 创建引擎文件
from src.engines.base import SimpleEngine

class M01ProjectPositioningEngine(SimpleEngine):
    engine_id = "engine.project-position"
    engine_name = "项目定位与约束定义"
    category = EngineCategory.FOUNDATION
    template_name = "foundation/m01_project_positioning.jinja2"
    dependencies = []

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        return {
            "project_name": task.input.get("project_name"),
            # ... 其他变量
        }

# 2. 在 src/engines/registry.py 中注册（使用自动发现）
# EngineRegistry 会自动发现所有 BaseEngine 子类

# 3. 创建对应的 Prompt 模板
# 在 src/prompts/foundation/ 创建 m01_project_positioning.jinja2
```

---

## 技术栈

| 层级 | 技术 | 版本 | 用途 |
|------|------|------|------|
| 语言 | Python | 3.11+ | 主开发语言 |
| Web 框架 | FastAPI | 0.110+ | HTTP API + WebSocket + SSE |
| ORM | SQLAlchemy 2.0 | async | 数据库访问 |
| 任务队列 | Celery + Redis | 5.3+ | 异步引擎任务执行 |
| LLM SDK | OpenAI Python SDK | 1.x | 调用阿里云百炼（兼容 OpenAI 协议） |
| 模板引擎 | Jinja2 | 3.1+ | Prompt 模板渲染 |
| 向量 | pgvector | 0.3+ | 向量存储 & 检索 |
| 校验 | Pydantic | 2.x | 数据校验 & 序列化 |
| 测试 | pytest + pytest-asyncio | 8.x | 单元 & 集成测试 |
| 代码质量 | ruff + mypy | latest | Lint + 类型检查 |

### 前端

- 框架：Next.js 14 (React 18) - App Router
- 包管理：pnpm ≥ 8
- 语言：TypeScript 5+
- UI 组件：shadcn/ui + Tailwind CSS
- 状态管理：Zustand + SWR
- 测试：Vitest (单元) + Playwright (E2E)

#### 前端目录结构

```
frontend/
├── app/                    # Next.js App Router 页面
│   ├── (auth)/            # 认证相关页面（登录）
│   └── (dashboard)/       # 主应用页面
│       ├── projects/      # 项目管理
│       │   └── [projectId]/  # 项目详情（章节、人物、势力等）
│       └── admin/         # 管理后台（用户、日志、指标）
├── components/            # React 组件
│   ├── chapter/          # 章节编辑相关
│   ├── characters/       # 人物管理
│   ├── common/           # 通用组件
│   └── layout/           # 布局组件
└── lib/
    └── api/              # API 客户端（类型定义在 types.ts）
```

---

## 关键配置

### 环境变量

核心环境变量（见 `.env` 或 `src/config.py`）：

```bash
# 应用
APP_ENV=dev                    # dev / staging / prod
APP_PORT=8000

# 数据库（阿里云 RDS PostgreSQL）
DB_HOST=localhost
DB_PORT=5432
DB_NAME=novel_ai
DB_USER=postgres
DB_PASSWORD=

# Redis（阿里云 Tair）
REDIS_URL=redis://localhost:6379/0

# 阿里云百炼
DASHSCOPE_API_KEY=sk-xxxxxxxx
LLM_DEFAULT_MODEL=qwen-plus
LLM_FALLBACK_MODEL=qwen-flash
LLM_CREATIVE_MODEL=qwen3-max

# Embedding
EMBEDDING_MODEL=text-embedding-v4
EMBEDDING_DIMENSIONS=1024

# 成本控制
COST_BUDGET_PER_CHAPTER=0.5    # 元/章
COST_BUDGET_DAILY=100.0        # 元/天

# JWT
JWT_SECRET=change-me-in-production
```

### LLM 客户端（阿里云百炼）

项目使用阿里云百炼 API（兼容 OpenAI 协议）：

```python
base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

---

## 文档导航

### 核心技术文档

- `docs/technical/11-Backend-Architecture.md` - 后端工程架构
- `docs/technical/08-Testing.md` - 测试与验收
- `docs/technical/09-Frontend-UX.md` - 前端交互与页面规范
- `docs/architecture/Multi-Agent-Architecture.md` - Multi-Agent 架构设计
- `docs/architecture/Prompt-Engineering-Guide.md` - Prompt 工程指南

### 模块文档

每个模块（M01-M15）在 `docs/modules/` 下都有详细的子文档：
- `README.md` - 模块概览
- `overview.md` - 功能详解
- `api.md` - API 设计
- `data-model.md` - 数据模型
- `implementation.md` - 实现指南
- `tests.md` - 测试计划

### 重要文件位置

| 功能 | 文件位置 |
|------|----------|
| 后端入口 | `src/main.py` |
| API 路由汇总 | `src/api/v1/router.py` |
| 数据库会话 | `src/db/session.py` |
| Redis 客户端 | `src/db/redis.py` |
| 配置管理 | `src/config.py` |
| LLM 客户端 | `src/services/llm_client.py` |
| 引擎任务定义 | `src/engines/task.py` |
| Prompt 模板 | `src/prompts/**/*.jinja2` |
| 数据模型 | `src/models/*.py` |
| Pydantic Schema | `src/schemas/*.py` |

---

## 项目目录结构

```
division_autoGpt_plus/
├── src/                      # 后端源码
│   ├── api/                 # API 层
│   │   ├── middleware/      # 中间件（CORS、错误处理、限流）
│   │   └── v1/              # v1 版本 API 路由
│   ├── core/                # 核心模块（异常、API Key）
│   ├── db/                  # 数据库（PostgreSQL、Redis）
│   ├── engines/             # 引擎系统
│   │   ├── foundation/      # M01-M07 基础设定引擎
│   │   ├── planning/        # M08-M12 规划引擎
│   │   └── generation/      # M13-M14 生成引擎
│   ├── models/              # SQLAlchemy 数据模型
│   ├── prompts/             # Jinja2 Prompt 模板
│   ├── rag/                 # RAG 记忆系统
│   ├── schemas/             # Pydantic 数据校验模型
│   ├── services/            # 业务服务层
│   ├── validators/          # 校验器（规则引擎、一致性检查）
│   └── monitoring/          # 监控（指标、追踪、告警）
├── frontend/                 # Next.js 前端
├── migrations/               # Alembic 数据库迁移
├── tests/                    # 测试代码
│   ├── unit/                # 单元测试
│   ├── integration/         # 集成测试
│   └── e2e/                 # 端到端测试
├── docs/                     # 文档
│   ├── modules/             # 模块详细文档（M01-M15）
│   ├── technical/           # 技术规范文档
│   └── architecture/        # 架构设计文档
└── monitoring/               # 监控配置（Prometheus、Grafana）
```

---

## 性能与质量指标

| 指标 | 目标 | 说明 |
|------|------|------|
| 单章生成耗时 P95 | ≤ 3 分钟 | 含 Stage1+Stage2+PostProcess |
| 章节一致性冲突率 | < 1% | 无 critical 级冲突 |
| 平均重写次数 | ≤ 1 | 重写上限 3 次 |
| 单章成本 | < $0.5 | LLM token 费用 |
| 生成成功率 | ≥ 95% | 含自动重试 |
| 系统可用性 | ≥ 99.5% | - |

---

## API 文档

开发模式下可访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI Schema: http://localhost:8000/openapi.json

API 路由前缀：`/api/v1/`
健康检查：`/health`
