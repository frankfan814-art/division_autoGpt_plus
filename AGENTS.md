# Agent Notes for This Repo

> 本仓库当前为“纯文档工程”，暂无可执行源码与脚本；以下命令与规范基于
> `docs/technical/*` 与模块文档的工程约定，用于未来代码落地时的默认执行方式。

## 1) 快速定位与现状

- 代码尚未落地，核心规范来自：
  - `docs/technical/11-Backend-Architecture.md`
  - `docs/technical/09-Frontend-UX.md`
  - `docs/technical/07-Operations.md`
  - `docs/technical/08-Testing.md`
  - `docs/technical/03-API.md`
- 未发现 Cursor/Copilot 规则文件（`.cursor/rules/`、`.cursorrules`、`.github/copilot-instructions.md`）。

## 2) Build / Lint / Test 命令（规划）

> 当前仓库无 `package.json` / `pyproject.toml`，以下命令为设计规范中建议的执行方式。

### 后端（Python / FastAPI）

- 创建虚拟环境并安装依赖（推荐 uv）
  - `uv venv .venv --python 3.11`
  - `source .venv/bin/activate`
  - `uv pip install -e ".[dev]"`
- Lint
  - `ruff check src`
  - `mypy src`
- 测试（全量）
  - `pytest`
  - `pytest --cov=src --cov-report=html`
- 运行单个测试文件
  - `pytest tests/modules/chapter_generation/test_xxx.py`
- 运行单个测试用例
  - `pytest tests/modules/chapter_generation/test_xxx.py -k "case_name"`
- 运行某类测试（按目录）
  - `pytest tests/modules/chapter_spec/unit/`
  - `pytest tests/modules/quality_review/integration/`
- 基准/性能测试（如存在标记）
  - `pytest tests/modules/chapter_spec/ -k benchmark --benchmark-only`

### 前端（Next.js / React / TS）

- 安装依赖（规划：pnpm ≥ 8）
  - `pnpm install`
- Lint（规划）
  - `pnpm lint`
- Build（规划）
  - `pnpm build`
- 测试（规划）
  - `pnpm test`
  - `pnpm test:e2e`
- 运行单个前端测试（Vitest/Playwright 规划）
  - `pnpm vitest path/to/test`
  - `pnpm playwright test path/to/spec`

### 容器化与本地运行（规划）

- `docker compose up -d`
- `docker compose logs -f backend`
- `docker compose exec backend alembic upgrade head`
- `docker compose up -d --build backend`

## 3) 代码风格与约定（后端）

### 命名与文件

- 文件名：`snake_case.py`
- 类名：`PascalCase`
- 函数/变量：`snake_case`
- 常量：`UPPER_SNAKE_CASE`
- 路由路径：`kebab-case`
- JSON 字段：前端 `camelCase`，后端内部 `snake_case`，序列化自动转换。

### imports 顺序（建议）

1. 标准库
2. 第三方
3. 项目内模块
4. 类型导入（如需使用 `typing.TYPE_CHECKING`）

### 类型与数据模型

- API 输入/输出统一使用 Pydantic 模型，响应包装 `ApiResponse` / `PaginatedResponse`。
- Pydantic 配置 `alias_generator=to_camel`，对外输出 `camelCase`。
- 所有服务层接口标注类型；异步函数使用 `async def`。

### 异步与 I/O

- 所有数据库与外部 I/O 使用 async；禁止在 async 上下文中进行同步阻塞调用。
- Redis、PostgreSQL、LLM 调用均走 async 客户端封装。

### 错误处理

- 统一异常基类 `AppError`，派生 `EngineError`/`ValidationError` 等。
- API 层使用全局异常处理器映射为统一 JSON 错误结构：
  - `{"success": false, "error": {"code", "message", "details"}}`
- 错误码与 `docs/technical/03-API.md` 对齐。

### 日志与追踪

- 结构化 JSON 日志，字段包含 `traceId`、`engineId`、`chapterNumber` 等。
- 关键节点打点：`engine.start`、`prompt.built`、`llm.request`、`quality.score` 等。

### 业务约定（引擎/流水线）

- 章节流水线：`M12 → M13 → M14 → M10`，重写最多 3 次。
- 规则引擎与 LLM 双轨校验，`critical` 触发强制重写或人工复核。

## 4) 代码风格与约定（前端）

### 命名与文件

- 组件：`PascalCase`，文件同名 `ComponentName.tsx`
- Hooks：`useXxx.ts`
- 页面路由：`app/**/page.tsx`

### imports 顺序（建议）

1. React / Next
2. 第三方库
3. 内部模块
4. 类型
5. 样式

### 类型与状态

- Props / API 响应必须定义 TypeScript 类型。
- 规划：Zustand + SWR，避免跨层直接修改全局状态。

### 错误处理

- 页面需包裹 ErrorBoundary。
- API 失败必须给出用户可操作提示（重试/查看详情）。

## 5) Prompt 与引擎实现规范（跨层）

- Prompt 三层结构：System / Context / Task。
- 每次引擎执行生成 Trace 记录，包含 prompt、modelConfig、metrics。
- Prompt 模板使用 Jinja2，模板命名与引擎 ID 对齐。

## 6) 目录与模块位置（规划）

- 后端：`src/`（FastAPI、engines、services、models、schemas、validators）
- 前端：`frontend/`（Next.js App Router + 组件库 + tests）
- 模块文档：`docs/modules/MXX-*`（包含 tests.md / api.md / data-model.md）

## 7) 注意事项

- `.env.*` 不入库，生产密钥来自 KMS/Secret 注入。
- 质量与一致性阈值严格遵循 `docs/technical/06-Quality-Review.md` 与 SRS 指标。
- 如果你要新增真实命令或脚本，请先在 `docs/technical/` 对应章节补齐说明。
