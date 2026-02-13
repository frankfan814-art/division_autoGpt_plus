# 15 基础设施与模型选型

> **版本**: 1.0.0
> **最后更新**: 2026-02-07
> **云服务商**: 阿里云（Alibaba Cloud）
> **相关文档**: [01-Architecture](./01-Architecture.md) | [10-Database-Design](./10-Database-Design.md) | [Prompt-Engineering-Guide](../architecture/Prompt-Engineering-Guide.md)

---

## 目录

- [1. 云服务概览](#1-云服务概览)
- [2. AI 大模型选型](#2-ai-大模型选型)
- [3. 数据库选型](#3-数据库选型)
- [4. 缓存选型](#4-缓存选型)
- [5. 对象存储](#5-对象存储)
- [6. 部署架构](#6-部署架构)
- [7. 成本估算](#7-成本估算)
- [8. 安全与合规](#8-安全与合规)

---

## 1. 云服务概览

| 分类 | 阿里云产品 | 用途 | 阶段 |
|------|-----------|------|------|
| **AI 大模型** | 阿里云百炼（DashScope） | LLM 推理、文本向量化 | 全阶段 |
| **关系型数据库** | RDS PostgreSQL 16 + pgvector | 主数据存储 + 向量检索 | 全阶段 |
| **缓存** | 云数据库 Tair（Redis 兼容） | 会话缓存、引擎状态 | 全阶段 |
| **对象存储** | OSS | 导出文件、备份、日志归档 | MVP+ |
| **容器服务** | ACK（Kubernetes）/ ECS | 应用部署 | 全阶段 |
| **日志** | SLS（日志服务） | 日志收集与告警 | MVP+ |
| **监控** | ARMS | APM 应用性能监控 | Production |
| **CDN** | 阿里云 CDN | 前端静态资源加速 | Production |
| **域名/证书** | DNS + SSL 证书服务 | 域名解析与 HTTPS | MVP+ |

---

## 2. AI 大模型选型

### 2.1 选型原则

本项目需要 **多层级模型策略**（非单一模型），原因：

| 维度 | 单模型方案 | 多层级方案（推荐） |
|------|-----------|-------------------|
| 成本 | ¥500+/2000章 | ¥250-350/2000章 |
| 质量 | 统一高质量 | 关键任务高质量，辅助任务够用 |
| 延迟 | 全链路慢 | 辅助任务快速响应 |
| 容错 | 单点故障 | 可降级备选 |

### 2.2 模型矩阵

| 模型 | 角色 | 适用引擎 | 上下文窗口 | 价格（元/百万 Token） | 调用占比 |
|------|------|----------|-----------|---------------------|---------|
| **qwen3-max** | 创意旗舰 | M01-M07 基础设定<br>M14 质量评审 | 262K | 输入 2.5 / 输出 10.0 | ~20% |
| **qwen-plus** | 主力模型 | M08-M12 规划<br>M13 章节生成 | 1M | 输入 0.8 / 输出 2.0 | ~60% |
| **qwen-flash** | 轻量提取 | 摘要提取、事实抽取<br>M10 状态更新、格式校验 | 1M | 输入 0.15 / 输出 1.5 | ~15% |
| **text-embedding-v4** | 向量化 | RAG 向量化 | 8K/文本 | 输入 0.5 | ~3% |
| **qwen3-rerank** | 重排序 | RAG 检索重排 | 32K | 输入 0.5 | ~2% |
| **deepseek-v3.2**（百炼托管） | 备选降级 | 全引擎降级兜底 | 128K | 输入 2.0 / 输出 3.0 | 仅降级 |

### 2.3 引擎-模型映射

```
┌───────────────────────────────────────────────────────┐
│                    引擎-模型映射                        │
├─────────────────┬────────────────┬────────────────────┤
│    引擎分类       │    首选模型     │     降级模型        │
├─────────────────┼────────────────┼────────────────────┤
│ M01 项目定位     │ qwen3-max      │ qwen-plus          │
│ M02 故事主题     │ qwen3-max      │ qwen-plus          │
│ M03 世界规则     │ qwen3-max      │ qwen-plus          │
│ M04 修炼体系     │ qwen3-max      │ qwen-plus          │
│ M05 金手指       │ qwen3-max      │ qwen-plus          │
│ M06 法宝系统     │ qwen3-max      │ qwen-plus          │
│ M07 势力组织     │ qwen3-max      │ qwen-plus          │
│ M08 时间线       │ qwen-plus      │ qwen-flash         │
│ M09 分卷结构     │ qwen-plus      │ qwen-flash         │
│ M09a 总纲       │ qwen-plus      │ qwen-flash         │
│ M10 角色状态     │ qwen-flash     │ —                  │
│ M11 伏笔系统     │ qwen-plus      │ qwen-flash         │
│ M12 章节大纲     │ qwen-plus      │ qwen-flash         │
│ M13 章节生成     │ qwen-plus      │ qwen-flash         │
│ M14 质量审核     │ qwen3-max      │ qwen-plus          │
├─────────────────┼────────────────┼────────────────────┤
│ RAG 向量化       │ text-embedding-v4 │ —               │
│ RAG 重排序       │ qwen3-rerank   │ —                  │
└─────────────────┴────────────────┴────────────────────┘
```

### 2.4 百炼 API 接入

阿里云百炼兼容 OpenAI SDK 协议：

```python
from openai import AsyncOpenAI

client = AsyncOpenAI(
    api_key="sk-xxxxxxxxxxxxxxxx",       # 百炼 API Key
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 与 OpenAI SDK 完全一致的调用方式
response = await client.chat.completions.create(
    model="qwen-plus",
    messages=[{"role": "user", "content": "..."}],
    temperature=0.7,
)
```

### 2.5 模型切换策略

```python
MODEL_FALLBACK_CHAIN = {
    "qwen3-max": ["qwen-plus", "deepseek-v3.2"],
    "qwen-plus": ["qwen-flash", "deepseek-v3.2"],
    "qwen-flash": ["deepseek-v3.2"],
}

# 降级触发条件：
# 1. HTTP 429（限流）→ 等待 + 降级
# 2. HTTP 500/503 → 直接降级
# 3. 超时 60s → 降级
# 4. 连续 3 次失败 → 降级 + 告警
```

---

## 3. 数据库选型

### 3.1 RDS PostgreSQL 16

| 配置项 | POC | MVP | Production |
|--------|-----|-----|------------|
| **实例规格** | rds.pg.s1.small (1C2G) | rds.pg.s2.large (2C4G) | rds.pg.m2.xlarge (4C16G) |
| **存储** | 20GB SSD | 100GB ESSD PL1 | 500GB ESSD PL2 |
| **连接数** | 100 | 400 | 2000 |
| **只读副本** | 无 | 无 | 1 只读副本 |
| **备份** | 手动 | 每日自动 7 天保留 | 每日自动 30 天 + binlog |
| **高可用** | 单机 | 双机高可用 | 双机高可用 + 跨 AZ |
| **月费估算** | ~¥80 | ~¥400 | ~¥2000 |

### 3.2 pgvector 扩展

```sql
-- 启用 pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- fact_store.embedding 列
-- 使用 text-embedding-v4 的 1024 维向量
ALTER TABLE fact_store ADD COLUMN embedding vector(1024);

-- 索引策略（见 10-Database-Design.md §5）
-- POC: IVFFlat (lists=100)
-- Production: HNSW (m=16, ef_construction=200)
```

---

## 4. 缓存选型

### 4.1 阿里云 Tair（Redis 兼容）

| 配置项 | POC | MVP | Production |
|--------|-----|-----|------------|
| **实例规格** | 社区版 1GB | 社区版 4GB | 性能增强型 8GB |
| **架构** | 单机 | 双副本 | 集群 2 分片 |
| **月费估算** | ~¥50 | ~¥200 | ~¥800 |

### 4.2 Redis Key 设计

详见 [10-Database-Design §4](./10-Database-Design.md)，核心 Key 模式：

| Key Pattern | 用途 | TTL |
|-------------|------|-----|
| `proj:{id}:lock` | 引擎互斥锁 | 5min |
| `proj:{id}:engine:{eid}:status` | 引擎执行状态 | 1h |
| `proj:{id}:settings:snapshot` | 设定快照缓存 | 30min |
| `proj:{id}:chapter:{num}:state` | 角色状态缓存 | 10min |
| `sse:{userId}:{taskId}` | SSE 消息队列 | 2h |
| `rate:{userId}:engine` | 引擎调用限流 | 1min 窗口 |

---

## 5. 对象存储

### 5.1 阿里云 OSS

| Bucket | 用途 | 存储类型 | 生命周期 |
|--------|------|---------|---------|
| `novel-ai-exports` | 导出的 EPUB/DOCX/TXT 文件 | 标准存储 | 30 天后转低频 |
| `novel-ai-backups` | 数据库备份、Prompt 模板备份 | 低频存储 | 永久保留 |
| `novel-ai-logs` | 引擎调用日志、Trace 归档 | 归档存储 | 90 天后转归档 |

---

## 6. 部署架构

### 6.1 总体拓扑

```
                     ┌─── 阿里云 CDN ───┐
                     │                   │
                 浏览器用户             浏览器用户
                     │
              ┌──────┴──────┐
              │   SLB/ALB   │          ← 负载均衡
              └──────┬──────┘
          ┌──────────┼──────────┐
          ▼          ▼          ▼
     ┌─────────┐ ┌─────────┐ ┌─────────┐
     │ Next.js │ │ FastAPI │ │ Celery  │   ← 应用容器
     │ Frontend│ │ Backend │ │ Worker  │
     └────┬────┘ └────┬────┘ └────┬────┘
          │           │           │
          │    ┌──────┴──────┐    │
          │    │  Tair/Redis │    │     ← 缓存 + 消息
          │    └──────┬──────┘    │
          │           │           │
          │    ┌──────┴──────┐    │
          └────┤ RDS PG 16  ├────┘     ← 主数据库 + pgvector
               │ + pgvector │
               └──────┬──────┘
                      │
               ┌──────┴──────┐
               │    OSS      │         ← 文件存储
               └─────────────┘
                      │
               ┌──────┴──────┐
               │ 百炼 DashScope │      ← AI 模型 API
               └──────────────┘
```

### 6.2 Docker Compose（开发环境）

```yaml
# docker-compose.yml
version: "3.8"

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - APP_ENV=dev
      - DB_HOST=postgres
      - REDIS_URL=redis://redis:6379/0
      - DASHSCOPE_API_KEY=${DASHSCOPE_API_KEY}
    depends_on:
      - postgres
      - redis

  celery-worker:
    build: ./backend
    command: celery -A src.workers.celery_app worker --loglevel=info
    environment:
      - DB_HOST=postgres
      - REDIS_URL=redis://redis:6379/0
      - DASHSCOPE_API_KEY=${DASHSCOPE_API_KEY}
    depends_on:
      - postgres
      - redis

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://backend:8000/api/v1

  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: novel_ai
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  pgdata:
```

### 6.3 Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim AS base
WORKDIR /app
COPY pyproject.toml .
RUN pip install uv && uv pip install --system -e .
COPY src/ src/
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```dockerfile
# frontend/Dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN npm install -g pnpm && pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM node:20-alpine AS runner
WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
CMD ["node", "server.js"]
```

---

## 7. 成本估算

### 7.1 AI 模型成本（每 2000 章）

| 模型 | 调用次数 | 平均输入 Token | 平均输出 Token | 费用/元 |
|------|---------|---------------|---------------|--------|
| qwen3-max | ~500 次 | 4K | 2K | 500×(4K×2.5+2K×10)/1M = **15** |
| qwen-plus | ~3000 次 | 6K | 3K | 3000×(6K×0.8+3K×2)/1M = **32.4** |
| qwen-flash | ~2000 次 | 3K | 1K | 2000×(3K×0.15+1K×1.5)/1M = **3.9** |
| text-embedding-v4 | ~50K 次 | 0.5K | — | 50K×0.5K×0.5/1M = **12.5** |
| qwen3-rerank | ~10K 次 | 2K | — | 10K×2K×0.5/1M = **10** |
| **合计** | | | | **~¥74** |

> 注：以上为理想估算。实际含重试、Quality Review 返工等，预算 **¥150-250/2000章**

### 7.2 云资源月费

| 阶段 | RDS | Tair | ECS/ACK | OSS | SLS | 合计/月 |
|------|-----|------|---------|-----|-----|---------|
| **POC** | ¥80 | ¥50 | ¥100(单 ECS) | ¥5 | ¥0 | **~¥235** |
| **MVP** | ¥400 | ¥200 | ¥500(2 ECS) | ¥20 | ¥30 | **~¥1,150** |
| **Production** | ¥2,000 | ¥800 | ¥3,000(ACK) | ¥100 | ¥200 | **~¥6,100** |

---

## 8. 安全与合规

### 8.1 网络安全

- 所有阿里云资源部署在同一 **VPC** 内
- RDS / Tair 仅开放 VPC 内网访问，禁止公网直连
- 百炼 API 通过 VPC 内网 Endpoint 调用（无公网出口费用）
- SLB 配置 WAF（Web 应用防火墙）

### 8.2 密钥管理

- 百炼 API Key 存储在阿里云 **KMS**（密钥管理服务）
- 环境变量通过 ACK ConfigMap / Secret 注入
- 开发环境使用 `.env` 文件，**禁止**提交到 Git

### 8.3 内容安全

- 生成内容通过阿里云 **内容安全（Green）** 服务做合规检测
- 敏感词库定期更新
- 质量审核引擎 M14 额外执行内容合规检查
