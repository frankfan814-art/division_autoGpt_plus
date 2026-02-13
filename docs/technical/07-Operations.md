# 07 运行、部署与可观测性

> **版本**: 1.1.0
> **最后更新**: 2026-02-07
> **云服务商**: 阿里云
> **相关文档**: [15-Infrastructure-Model](./15-Infrastructure-Model.md) | [11-Backend-Architecture](./11-Backend-Architecture.md)

---

## 目录

- [1. 运行环境约束](#1-运行环境约束)
- [2. 配置与环境变量](#2-配置与环境变量)
- [3. Docker 容器化](#3-docker-容器化)
- [4. 部署方案](#4-部署方案)
- [5. 日志规范](#5-日志规范)
- [6. 监控与告警](#6-监控与告警)
- [7. 故障处理](#7-故障处理)
- [8. CI/CD 流水线](#8-cicd-流水线)

---

## 1. 运行环境约束

| 组件 | 技术 | 版本 | 说明 |
|------|------|------|------|
| **语言** | Python | 3.11+ | FastAPI 后端 |
| **前端** | Node.js | 20 LTS | Next.js 14+ |
| **数据库** | 阿里云 RDS PostgreSQL | 16 + pgvector | 主数据 + 向量检索 |
| **缓存** | 阿里云 Tair（Redis 兼容） | 7.x | 会话缓存、引擎状态、消息队列 |
| **LLM 服务** | 阿里云百炼（DashScope） | — | qwen3-max / qwen-plus / qwen-flash / text-embedding-v4 |
| **对象存储** | 阿里云 OSS | — | 导出文件、备份、日志归档 |
| **容器** | Docker | 24+ | 本地开发 + 生产部署 |
| **编排** | Docker Compose / ACK | — | 开发用 Compose，生产用 ACK(K8s) |

---

## 2. 配置与环境变量

### 2.1 完整变量清单

| 变量 | 说明 | 示例 | 必需 |
|------|------|------|------|
| `APP_ENV` | 环境标识 | dev / staging / prod | ✅ |
| `APP_PORT` | 后端端口 | 8000 | ✅ |
| `DB_HOST` | RDS 主机地址 | `pgm-xxx.pg.rds.aliyuncs.com` | ✅ |
| `DB_PORT` | RDS 端口 | 5432 | ✅ |
| `DB_NAME` | 数据库名 | novel_ai | ✅ |
| `DB_USER` | 数据库用户 | novel_app | ✅ |
| `DB_PASSWORD` | 数据库密码 | (KMS 注入) | ✅ |
| `REDIS_URL` | Tair 连接串 | `redis://:pwd@r-xxx.redis.rds.aliyuncs.com:6379/0` | ✅ |
| `DASHSCOPE_API_KEY` | 百炼 API Key | sk-xxxxxxxx | ✅ |
| `LLM_DEFAULT_MODEL` | 默认主力模型 | qwen-plus | ✅ |
| `LLM_CREATIVE_MODEL` | 创意旗舰模型 | qwen3-max | ✅ |
| `LLM_FALLBACK_MODEL` | 降级模型 | qwen-flash | ✅ |
| `EMBEDDING_MODEL` | 向量化模型 | text-embedding-v4 | ✅ |
| `OSS_ENDPOINT` | OSS Endpoint | `oss-cn-hangzhou.aliyuncs.com` | MVP+ |
| `OSS_BUCKET` | OSS Bucket | novel-ai-exports | MVP+ |
| `OSS_ACCESS_KEY_ID` | OSS AK | (KMS 注入) | MVP+ |
| `OSS_ACCESS_KEY_SECRET` | OSS SK | (KMS 注入) | MVP+ |
| `JWT_SECRET` | JWT 签名密钥 | (KMS 注入) | ✅ |
| `COST_BUDGET_PER_CHAPTER` | 单章成本预算（元） | 0.5 | ✅ |
| `COST_BUDGET_DAILY` | 日成本预算（元） | 100 | ✅ |
| `MAX_REWRITE_COUNT` | 最大重写次数 | 3 | ✅ |

### 2.2 多环境配置

```
.env.dev          # 本地开发（Docker Compose）
.env.staging      # 预发布（阿里云 ECS）
.env.prod         # 生产（阿里云 ACK）
```

> ⚠️ `.env.*` 文件禁止提交 Git，已在 `.gitignore` 中排除。
> 生产密钥通过阿里云 KMS + ACK Secret 注入。

---

## 3. Docker 容器化

### 3.1 服务组成

```yaml
# docker-compose.yml — 见 15-Infrastructure-Model.md §6.2 完整配置
services:
  backend:       # FastAPI 主服务（uvicorn）
  celery-worker: # Celery 异步任务（引擎执行、导出）
  frontend:      # Next.js 前端
  postgres:      # pgvector/pgvector:pg16（开发环境）
  redis:         # redis:7-alpine（开发环境）
```

### 3.2 启动命令

```bash
# 开发环境一键启动
docker compose up -d

# 查看后端日志
docker compose logs -f backend

# 数据库迁移
docker compose exec backend alembic upgrade head

# 重建单个服务
docker compose up -d --build backend
```

---

## 4. 部署方案

### 4.1 分阶段部署策略

| 阶段 | 基础设施 | 部署方式 | 实例数 |
|------|---------|---------|--------|
| **POC** | 单 ECS (2C4G) | Docker Compose 全部署 | Backend ×1, Worker ×1, Frontend ×1 |
| **MVP** | 2 ECS (4C8G) | Docker Compose + RDS + Tair | Backend ×2, Worker ×2, Frontend ×1 |
| **Production** | ACK 集群 | Kubernetes + Helm | Backend ×3, Worker ×5, Frontend ×2 |

### 4.2 生产部署拓扑

```
Internet
    │
    ▼
┌─── ALB（应用负载均衡）──────────────────────┐
│   /           → Frontend Pod ×2            │
│   /api/v1     → Backend Pod ×3             │
│   /api/v1/*/stream → Backend Pod (SSE)     │
└────────────────────────────────────────────┘
              │
    ┌─────────┼─────────┐
    ▼         ▼         ▼
  Backend   Celery    Celery-Beat
  Pod ×3   Worker ×5  Pod ×1
    │         │
    ├─────────┤
    ▼         ▼
┌───────┐ ┌───────┐
│  RDS  │ │ Tair  │    ← VPC 内网访问
│ PG16  │ │ Redis │
└───────┘ └───────┘
    │
    ▼
┌───────┐ ┌──────────┐
│  OSS  │ │ DashScope│  ← 百炼 API
└───────┘ └──────────┘
```

---

## 5. 日志规范

### 5.1 结构化日志

所有日志必须为 **JSON 格式**，包含以下标准字段：

```json
{
  "timestamp": "2026-02-07T12:00:00.000Z",
  "level": "INFO",
  "traceId": "abc-123-def",
  "projectId": "uuid",
  "engineId": "M13",
  "chapterNumber": 42,
  "userId": "uuid",
  "message": "Chapter generation completed",
  "duration_ms": 15230,
  "model": "qwen-plus",
  "input_tokens": 5832,
  "output_tokens": 3210,
  "cost_yuan": 0.011
}
```

### 5.2 关键日志节点

| 阶段 | 日志事件 | Level |
|------|---------|-------|
| 引擎启动 | `engine.start` | INFO |
| Prompt 组装完成 | `prompt.built` | DEBUG |
| LLM 调用开始 | `llm.request` | INFO |
| LLM 调用完成 | `llm.response` | INFO |
| LLM 调用失败 | `llm.error` | ERROR |
| 模型降级 | `llm.fallback` | WARN |
| 解析输出 | `engine.parse` | DEBUG |
| 质量评分 | `quality.score` | INFO |
| 规则冲突检测 | `quality.conflict` | WARN/ERROR |
| 重写触发 | `engine.rewrite` | WARN |
| 引擎完成 | `engine.complete` | INFO |
| 成本超限 | `cost.exceeded` | ERROR |

### 5.3 日志收集

- **开发环境**：stdout + Docker logs
- **MVP+**：阿里云 SLS（日志服务），通过 Logtail 自动采集容器日志
- **告警规则**：SLS 告警 → 钉钉 Webhook / 短信

---

## 6. 监控与告警

### 6.1 核心指标

| 分类 | 指标 | 阈值 | 告警级别 |
|------|------|------|---------|
| **生成质量** | 冲突率 (conflict_rate) | > 5% | P1 |
| **生成质量** | 平均重写次数 (avg_rewrite) | > 2.0 | P2 |
| **性能** | 单章生成耗时 (chapter_latency_p95) | > 120s | P2 |
| **性能** | API 响应 P99 | > 3s | P1 |
| **成本** | 每章成本 (cost_per_chapter) | > ¥0.5 | P2 |
| **成本** | 日成本 (daily_cost) | > ¥100 | P1 |
| **稳定性** | 引擎失败率 (engine_failure_rate) | > 3% | P1 |
| **稳定性** | LLM 超时率 (llm_timeout_rate) | > 5% | P2 |
| **RAG** | 检索错误率 (rag_error_rate) | > 10% | P2 |
| **RAG** | 检索空结果率 (rag_empty_rate) | > 20% | P3 |
| **RAG** | 检索回退率 (rag_fallback_rate) | > 20% | P3 |
| **RAG** | 平均检索延迟 (rag_avg_latency_ms) | > 200ms | P2 |
| **资源** | RDS CPU 使用率 | > 80% | P2 |
| **资源** | Tair 内存使用率 | > 85% | P2 |

**RAG 指标说明（与系统实现对齐）**
- `rag_error_rate` = `error_count / request_count`
- `rag_empty_rate` = `empty_count / request_count`
- `rag_fallback_rate` = `fallback_count / request_count`
- `rag_avg_latency_ms` = `avg_latency_ms`

### 6.2 监控工具

| 工具 | 用途 | 阶段 |
|------|------|------|
| 内置 `/health` 端点 | K8s 存活/就绪探针 | 全阶段 |
| 内置 `/metrics` 端点 | Prometheus 格式指标 | MVP+ |
| 内置 `/metrics/projects/{project_id}` 端点 | 项目级统一指标汇总（质量/引擎/RAG/进度） | MVP |
| 阿里云 ARMS | APM（链路追踪、慢查询） | Production |
| 阿里云 CloudMonitor | RDS/Tair/ECS 基础监控 | MVP+ |
| 阿里云 SLS Dashboard | 自定义业务看板 | MVP+ |

---

## 7. 故障处理

### 7.1 故障分级

| 级别 | 触发条件 | 自动处理 | 人工介入 |
|------|---------|---------|---------|
| **P0 Critical** | 数据库不可用 / 全引擎失败 | 停止生成，进入保护模式 | 立即（15min 内） |
| **P1 High** | LLM 全模型不可用 / 成本超限 | 暂停队列，等待恢复 | 1 小时内 |
| **P2 Medium** | 单模型超时 > 50% / 冲突率突增 | 自动降级模型 | 4 小时内 |
| **P3 Low** | 非核心功能异常（导出/日志） | 记录告警 | 下个工作日 |

### 7.2 自动恢复策略

```python
# 故障降级链
MODEL_FALLBACK = {
    "qwen3-max":  ["qwen-plus", "deepseek-v3.2"],
    "qwen-plus":  ["qwen-flash", "deepseek-v3.2"],
    "qwen-flash": ["deepseek-v3.2"],
}

# 重试策略（指数退避）
RETRY_CONFIG = {
    "max_retries": 3,
    "base_delay": 2,      # 秒
    "max_delay": 30,       # 秒
    "backoff_factor": 2,
}

# 熔断器（Circuit Breaker）
CIRCUIT_BREAKER = {
    "failure_threshold": 5,    # 连续 5 次失败
    "recovery_timeout": 60,    # 60 秒后尝试恢复
    "half_open_requests": 2,   # 半开状态允许 2 次探测
}
```

---

## 8. CI/CD 流水线

### 8.1 Git 分支策略

```
main          ← 生产发布（tag 触发部署）
  └── develop ← 开发集成
       ├── feature/xxx ← 功能分支
       └── hotfix/xxx  ← 紧急修复
```

### 8.2 流水线阶段

```
┌──────┐    ┌──────┐    ┌──────┐    ┌──────┐    ┌──────┐
│ Lint │ → │ Test │ → │ Build│ → │ Push │ → │Deploy│
│ ruff │    │pytest│    │Docker│    │  ACR │    │ ACK  │
│ mypy │    │ cov  │    │Image │    │      │    │      │
└──────┘    └──────┘    └──────┘    └──────┘    └──────┘
```

| 阶段 | 工具 | 触发条件 |
|------|------|---------|
| **Lint** | ruff + mypy + eslint | 每次 push |
| **Test** | pytest (≥80% 覆盖率) | 每次 push |
| **Build** | Docker buildx | merge to develop/main |
| **Push** | 阿里云 ACR（容器镜像服务） | build 成功 |
| **Deploy Staging** | ACK + Helm | merge to develop |
| **Deploy Production** | ACK + Helm (manual approval) | tag on main |

### 8.3 阿里云容器镜像

```bash
# 镜像仓库地址
registry.cn-hangzhou.aliyuncs.com/novel-ai/backend:latest
registry.cn-hangzhou.aliyuncs.com/novel-ai/frontend:latest
registry.cn-hangzhou.aliyuncs.com/novel-ai/celery-worker:latest
```
