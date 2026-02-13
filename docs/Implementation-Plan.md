# 实现执行步骤（从零落地到可验收）

> 目的：按步骤推进代码落地，确保实现与 PRD/SRS/technical 文档一致，并可被验证清单验收。
> 前提：当前仓库为纯文档工程，以下为推荐实施流程与执行顺序。

## 0) 全局准备

- 统一阅读范围：
  - 需求：`docs/PRD.md`、`docs/SRS/*`
  - 技术规范：`docs/technical/*`
  - 模块规范：`docs/modules/*`
- 使用验证清单：`docs/Verification-Checklist.md`
- 建议分支：`feature/initial-implementation`

## 1) 初始化工程骨架

### 1.1 后端目录结构

- 创建目录结构（参考 `docs/technical/11-Backend-Architecture.md`）：
  - `src/`、`src/api/`、`src/engines/`、`src/models/`、`src/schemas/`
  - `src/services/`、`src/db/`、`src/prompts/`、`src/validators/`
  - `src/workers/`、`src/utils/`、`migrations/`

### 1.2 前端目录结构

- 创建目录结构（参考 `docs/technical/09-Frontend-UX.md`）：
  - `frontend/app/`、`frontend/components/`、`frontend/lib/`
  - `frontend/styles/`、`frontend/tests/`

### 1.3 CLI 目录结构

- 创建 `cli/`（或 `tools/cli/`）并确定入口脚本命名

## 2) 后端基础设施与通用模块

### 2.1 依赖与运行环境

- 添加 `pyproject.toml`（依赖参考 `docs/technical/11-Backend-Architecture.md`）
- 初始化虚拟环境并安装依赖

### 2.2 配置与启动

- 配置 `src/config.py`（Pydantic Settings）
- 创建 FastAPI App Factory（`src/main.py`）
- 添加 CORS、全局错误处理、中间件

### 2.3 日志与追踪

- 结构化 JSON 日志（包含 `traceId` 等标准字段）
- 在关键流程埋点（`engine.start`、`prompt.built` 等）

### 2.4 数据库与缓存

- 建立 async SQLAlchemy 连接与 Session
- Redis 连接池
- Alembic 迁移结构

## 3) 核心领域模型与类型系统

### 3.1 数据模型

- 根据 `docs/technical/02-Data-Model.md` 和各模块 `data-model.md` 建立 ORM
- 确保关键实体：Project/Character/Chapter/Fact/Foreshadowing/QualityReport/Trace

### 3.2 Pydantic Schema

- 建立 API 请求/响应 Schema
- 统一响应包裹 `ApiResponse` / `PaginatedResponse`
- 配置 `alias_generator=to_camel`

## 4) 引擎框架与编排

### 4.1 引擎基类与注册

- BaseEngine 抽象类、EngineRegistry
- 引擎执行任务模型（EngineTask/EngineResult）

### 4.2 Prompt 与 LLM 客户端

- PromptBuilder（三层结构：System/Context/Task）
- LLM Client（DashScope 兼容 OpenAI）

### 4.3 RAG 检索层

- Embedding、IndexManager、RetrievalCoordinator
- L1/L2/L3 数据分层策略

## 5) 模块实现顺序（推荐）

### 5.1 基础设定层（M01-M07）

- M01 项目定位
- M02 故事母题
- M03 世界规则
- M04 修炼体系
- M05 金手指
- M06 功法法宝
- M07 势力结构

### 5.2 结构规划层（M08-M12）

- M08 时间轴
- M09 分卷结构
- M09a 整体大纲
- M10 人物状态
- M11 伏笔系统
- M12 章节规格

### 5.3 生成与审核层（M13-M14）

- M13 章节生成（Stage1/Stage2）
- M14 质量审核（评分/一致性/重写决策）

### 5.4 CLI 工具（M15）

- 实现命令：modules list / run / status / logs / queue / retry / cancel / metrics / export

## 6) API 层实现

- 按 `docs/technical/03-API.md` 与各模块 `api.md` 添加路由
- 按模块划分 router 文件
- 统一错误处理与错误码映射

## 7) 前端实现（如需）

- 初始化 Next.js App Router
- 基础布局与关键页面（按 `docs/technical/09-Frontend-UX.md` 页面清单）
- API Client（ky/fetch）与类型定义
- ErrorBoundary、状态管理（Zustand + SWR）

## 8) 流水线与一致性约束

- 流水线顺序：M12 → M13 → M14 → M10
- 双轨校验：HardValidator + LLM ConsistencyChecker
- 重写上限 3 次，超过进入人工复核

## 9) 测试与质量门禁

- 单元测试：核心算法与规则
- 集成测试：M12/M13/M14 串联
- E2E：端到端生成审核流程
- 运行入口参考各模块 `tests.md`

## 10) 验证与验收

- 使用 `docs/Verification-Checklist.md` 全量核对
- 性能与成本指标对照 `docs/SRS/06-Acceptance-Criteria.md`
- 形成最终评测报告（参考 `docs/SRS/07-Evaluation-Definition.md`）

## 11) 里程碑建议

- M1：完成后端基础架构 + M01-M04
- M2：完成 M05-M12
- M3：完成 M13-M14 + 流水线
- M4：CLI + 可视化前端（如需）
- M5：全量测试与验收
