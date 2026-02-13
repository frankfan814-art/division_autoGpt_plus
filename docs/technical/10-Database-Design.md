# 10 数据库设计与存储方案

> **版本**: 1.0.0
> **最后更新**: 2026-02-07
> **相关文档**: [02-Data-Model](./02-Data-Model.md) | [RAG-Technical-Design](../architecture/RAG-Technical-Design.md) | [15-Infrastructure-Model](./15-Infrastructure-Model.md)

---

## 目录

- [1. 存储架构总览](#1-存储架构总览)
- [2. PostgreSQL 表设计（DDL）](#2-postgresql-表设计ddl)
- [3. pgvector 向量索引设计](#3-pgvector-向量索引设计)
- [4. Redis 键设计](#4-redis-键设计)
- [5. 索引策略](#5-索引策略)
- [6. 数据库迁移策略](#6-数据库迁移策略)
- [7. 分区与归档策略](#7-分区与归档策略)
- [8. 连接池与性能调优](#8-连接池与性能调优)

---

## 1. 存储架构总览

```
┌─────────────────────────────────────────────────────────────┐
│                   阿里云 RDS PostgreSQL 16                    │
│                                                               │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────┐ │
│  │  结构化数据    │  │  向量数据      │  │  JSON 半结构化数据    │ │
│  │  (关系表)      │  │  (pgvector)   │  │  (JSONB 列)          │ │
│  │              │  │              │  │                     │ │
│  │  project     │  │  embedding   │  │  engine_result      │ │
│  │  character   │  │  (1024维)    │  │  prompt_template    │ │
│  │  chapter     │  │              │  │  quality_report     │ │
│  │  fact_store  │  │              │  │                     │ │
│  └─────────────┘  └──────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘

┌───────────────────┐  ┌───────────────────┐
│  阿里云 Redis (Tair) │  │  阿里云 OSS          │
│                   │  │                   │
│  热缓存 / Session │  │  导出文件          │
│  任务队列         │  │  备份快照          │
│  分布式锁         │  │  Prompt 模板归档   │
└───────────────────┘  └───────────────────┘
```

**选型理由**（详见 [15-Infrastructure-Model.md](./15-Infrastructure-Model.md)）：

| 存储引擎 | 阿里云产品 | 用途 | 原文档中的 Weaviate 方案 |
|---------|----------|------|------------------------|
| PostgreSQL 16 | RDS PostgreSQL | 全部结构化数据 | 保持不变 |
| pgvector | RDS PostgreSQL 扩展 | 向量存储 + 相似度检索 | **替代 Weaviate**，减少运维复杂度 |
| Redis 7 | Redis 版（Tair） | 缓存 + 队列 | 保持不变 |
| OSS | 对象存储 | 文件导出 | 新增 |

---

## 2. PostgreSQL 表设计（DDL）

### 2.1 通用约定

```sql
-- 所有表使用 UUID 主键
-- 所有表包含 created_at / updated_at 时间戳
-- 软删除使用 deleted_at（NULL = 未删除）
-- JSONB 用于半结构化字段
-- 枚举使用 PostgreSQL ENUM 类型

-- 启用扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";        -- pgvector
CREATE EXTENSION IF NOT EXISTS "pg_trgm";       -- 三字母组索引（模糊搜索）
```

### 2.2 用户与项目

```sql
-- ============================================================
-- 用户表
-- ============================================================
CREATE TABLE "user" (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username        VARCHAR(100) NOT NULL UNIQUE,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'author'
                    CHECK (role IN ('admin', 'author', 'reviewer', 'viewer')),
    avatar_url      VARCHAR(500),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- ============================================================
-- 项目表
-- ============================================================
CREATE TABLE project (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner_id        UUID NOT NULL REFERENCES "user"(id),
    title           VARCHAR(200) NOT NULL,
    genre           VARCHAR(50) NOT NULL DEFAULT 'xianxia',
    target_chapters INTEGER NOT NULL DEFAULT 2000,
    status          VARCHAR(20) NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'planning', 'generating', 'completed', 'archived')),
    config          JSONB NOT NULL DEFAULT '{}',
    -- config 存放 M01 项目定位的结构化输出
    -- { targetAudience, subGenre, themes[], prohibitions[], ... }
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

CREATE INDEX idx_project_owner ON project(owner_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_project_status ON project(status) WHERE deleted_at IS NULL;
```

### 2.3 引擎设定（M01-M07 输出）

```sql
-- ============================================================
-- 引擎设定存储（M01-M07 每个引擎的结构化输出）
-- 通用表，通过 engine_id 区分不同引擎
-- ============================================================
CREATE TABLE engine_setting (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    engine_id       VARCHAR(50) NOT NULL,
    -- 'engine.project-position', 'engine.story-theme', 'engine.world-rules',
    -- 'engine.cultivation-system', 'engine.golden-finger', 'engine.artifacts',
    -- 'engine.faction'
    version         INTEGER NOT NULL DEFAULT 1,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE,
    data            JSONB NOT NULL,
    -- data 存放各引擎的完整输出 JSON
    source          VARCHAR(20) NOT NULL DEFAULT 'llm'
                    CHECK (source IN ('llm', 'manual_edit', 'import')),
    trace_id        UUID,     -- 关联 engine_trace
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, engine_id, version)
);

CREATE INDEX idx_engine_setting_current
    ON engine_setting(project_id, engine_id)
    WHERE is_current = TRUE;
```

### 2.4 角色与角色状态（M10）

```sql
-- ============================================================
-- 角色表
-- ============================================================
CREATE TABLE character (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    name            VARCHAR(100) NOT NULL,
    aliases         VARCHAR(500),               -- 别名，逗号分隔
    role_type       VARCHAR(20) NOT NULL DEFAULT 'supporting'
                    CHECK (role_type IN ('protagonist', 'antagonist', 'supporting', 'mob')),
    first_appeared  INTEGER,                    -- 首次出场章节号
    is_alive        BOOLEAN NOT NULL DEFAULT TRUE,
    death_chapter   INTEGER,
    description     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, name)
);

CREATE INDEX idx_character_project ON character(project_id);

-- ============================================================
-- 角色状态快照（每章生成后更新）
-- ============================================================
CREATE TABLE character_state (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    character_id    UUID NOT NULL REFERENCES character(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    realm           VARCHAR(100),               -- 境界，如 '筑基中期'
    sub_realm       VARCHAR(100),               -- 子境界
    realm_level     INTEGER,                    -- 境界数值化等级（用于比较）
    location        VARCHAR(200),               -- 当前位置
    health_status   VARCHAR(50) DEFAULT 'normal'
                    CHECK (health_status IN ('normal', 'injured', 'critical', 'dead', 'sealed')),
    techniques      JSONB DEFAULT '[]',         -- 已掌握功法 ["九天剑诀", ...]
    inventory       JSONB DEFAULT '[]',         -- 持有物品
    relationships   JSONB DEFAULT '{}',         -- { "苏灵儿": "恋人", "叶老": "师父" }
    power_level     NUMERIC(10,2),              -- 战力评估值
    mood            VARCHAR(50),                -- 当前情绪
    state_summary   TEXT,                       -- 状态摘要文本
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (character_id, chapter_number)
);

-- 查询某角色最新状态
CREATE INDEX idx_character_state_latest
    ON character_state(character_id, chapter_number DESC);

-- 查询某章节所有角色状态
CREATE INDEX idx_character_state_chapter
    ON character_state(project_id, chapter_number);
```

### 2.5 事实库（RAG 核心）

```sql
-- ============================================================
-- 事实库（M13/M14 回写，RAG 检索源）
-- ============================================================
CREATE TYPE fact_type AS ENUM ('event', 'state', 'relation', 'location', 'rule', 'dialogue');

CREATE TABLE fact_store (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    fact_type       fact_type NOT NULL,
    entities        VARCHAR(500)[] NOT NULL DEFAULT '{}',  -- 涉及的角色/地点/物品名
    content         TEXT NOT NULL,
    importance      SMALLINT NOT NULL DEFAULT 5            -- 1-10 重要性评分
                    CHECK (importance BETWEEN 1 AND 10),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,         -- 是否仍然有效
    superseded_by   UUID REFERENCES fact_store(id),        -- 被哪条事实更新
    embedding       vector(1024),                          -- text-embedding-v4 向量
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- 用于去重
    content_hash    VARCHAR(64) NOT NULL                   -- SHA-256(content)
);

-- 向量相似度检索（IVFFlat 索引，适合百万级数据）
CREATE INDEX idx_fact_embedding
    ON fact_store USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- 按项目+章节查询
CREATE INDEX idx_fact_project_chapter
    ON fact_store(project_id, chapter_number DESC)
    WHERE is_active = TRUE;

-- 按实体名检索
CREATE INDEX idx_fact_entities
    ON fact_store USING GIN (entities);

-- 按类型+项目查询
CREATE INDEX idx_fact_type
    ON fact_store(project_id, fact_type)
    WHERE is_active = TRUE;
```

### 2.6 时间轴与伏笔

```sql
-- ============================================================
-- 时间轴事件（M08）
-- ============================================================
CREATE TABLE timeline_event (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    event_summary   TEXT NOT NULL,
    event_type      VARCHAR(30) NOT NULL DEFAULT 'plot'
                    CHECK (event_type IN ('plot', 'battle', 'breakthrough', 'encounter', 'discovery', 'disaster')),
    impact_level    SMALLINT NOT NULL DEFAULT 3
                    CHECK (impact_level BETWEEN 1 AND 5),
    participants    VARCHAR(100)[] DEFAULT '{}',
    location        VARCHAR(200),
    in_world_time   VARCHAR(200),               -- 世界观内时间描述
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_timeline_project ON timeline_event(project_id, chapter_number);

-- ============================================================
-- 伏笔系统（M11）
-- ============================================================
CREATE TYPE foreshadow_status AS ENUM ('planted', 'hinted', 'pending', 'resolved', 'abandoned');

CREATE TABLE foreshadowing (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    summary         TEXT NOT NULL,
    status          foreshadow_status NOT NULL DEFAULT 'planted',
    planted_chapter INTEGER NOT NULL,
    target_chapter  INTEGER,                    -- 预期回收章节
    resolved_chapter INTEGER,                   -- 实际回收章节
    importance      SMALLINT NOT NULL DEFAULT 5
                    CHECK (importance BETWEEN 1 AND 10),
    related_characters VARCHAR(100)[] DEFAULT '{}',
    hint_chapters   INTEGER[] DEFAULT '{}',     -- 提示/暗示的章节列表
    resolution_text TEXT,                        -- 回收时的具体描述
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_foreshadow_project ON foreshadowing(project_id);
CREATE INDEX idx_foreshadow_active
    ON foreshadowing(project_id, status)
    WHERE status IN ('planted', 'hinted', 'pending');
```

### 2.7 分卷与大纲

```sql
-- ============================================================
-- 分卷结构（M09）
-- ============================================================
CREATE TABLE volume (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    volume_number   INTEGER NOT NULL,
    title           VARCHAR(200) NOT NULL,
    theme           TEXT,
    start_chapter   INTEGER NOT NULL,
    end_chapter     INTEGER NOT NULL,
    summary         TEXT,
    data            JSONB DEFAULT '{}',         -- M09 完整输出
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, volume_number)
);

-- ============================================================
-- 整体大纲（M09a）
-- ============================================================
CREATE TABLE overall_outline (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    version         INTEGER NOT NULL DEFAULT 1,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE,
    data            JSONB NOT NULL,             -- M09a 完整输出
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, version)
);
```

### 2.8 章节（M12/M13/M14）

```sql
-- ============================================================
-- 章节规格（M12 输出）
-- ============================================================
CREATE TABLE chapter_spec (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE,
    title           VARCHAR(200),
    plot_goal       TEXT,                        -- 剧情目标
    scene_list      JSONB DEFAULT '[]',          -- 场景列表
    retrieval_keys  VARCHAR(200)[] DEFAULT '{}',  -- RAG 检索关键词
    required_foreshadowings UUID[] DEFAULT '{}',  -- 需处理的伏笔 ID
    characters_involved UUID[] DEFAULT '{}',      -- 涉及角色 ID
    data            JSONB NOT NULL,               -- M12 完整输出
    trace_id        UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, chapter_number, version)
);

CREATE INDEX idx_chapter_spec_current
    ON chapter_spec(project_id, chapter_number)
    WHERE is_current = TRUE;

-- ============================================================
-- 章节内容（M13 输出）
-- ============================================================
CREATE TABLE chapter_content (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE,
    title           VARCHAR(200) NOT NULL,
    content         TEXT NOT NULL,                -- 正文
    word_count      INTEGER NOT NULL DEFAULT 0,
    skeleton        JSONB,                        -- Stage-1 骨架 JSON
    metadata        JSONB DEFAULT '{}',           -- 情绪/冲突/引用清单等
    status          VARCHAR(20) NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'reviewing', 'approved', 'published', 'rewriting')),
    rewrite_count   SMALLINT NOT NULL DEFAULT 0,
    spec_id         UUID REFERENCES chapter_spec(id),
    trace_id        UUID,                         -- M13 引擎 trace
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, chapter_number, version)
);

CREATE INDEX idx_chapter_content_current
    ON chapter_content(project_id, chapter_number)
    WHERE is_current = TRUE;

CREATE INDEX idx_chapter_content_status
    ON chapter_content(project_id, status);

-- ============================================================
-- 质量审核报告（M14 输出）
-- ============================================================
CREATE TABLE quality_report (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    chapter_number  INTEGER NOT NULL,
    chapter_version INTEGER NOT NULL,              -- 对应 chapter_content.version
    content_id      UUID NOT NULL REFERENCES chapter_content(id),

    -- 五维评分（0-100）
    score_plot          SMALLINT NOT NULL CHECK (score_plot BETWEEN 0 AND 100),
    score_character     SMALLINT NOT NULL CHECK (score_character BETWEEN 0 AND 100),
    score_writing       SMALLINT NOT NULL CHECK (score_writing BETWEEN 0 AND 100),
    score_foreshadowing SMALLINT NOT NULL CHECK (score_foreshadowing BETWEEN 0 AND 100),
    score_pacing        SMALLINT NOT NULL CHECK (score_pacing BETWEEN 0 AND 100),
    score_total         NUMERIC(5,2) GENERATED ALWAYS AS (
        (score_plot * 0.25 + score_character * 0.25 + score_writing * 0.20 +
         score_foreshadowing * 0.15 + score_pacing * 0.15)
    ) STORED,

    -- 一致性检查
    conflicts       JSONB DEFAULT '[]',            -- 冲突列表
    conflict_count  INTEGER NOT NULL DEFAULT 0,
    has_critical     BOOLEAN NOT NULL DEFAULT FALSE,

    -- 决策
    decision        VARCHAR(20) NOT NULL
                    CHECK (decision IN ('approve', 'rewrite', 'manual_review')),
    feedback        TEXT,
    rewrite_instructions TEXT,

    trace_id        UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_quality_report_chapter
    ON quality_report(project_id, chapter_number, chapter_version DESC);
```

### 2.9 引擎执行追踪（Prompt 调试核心表）

```sql
-- ============================================================
-- 引擎执行 Trace（支撑 Prompt 调试面板）
-- ============================================================
CREATE TABLE engine_trace (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    engine_id       VARCHAR(50) NOT NULL,
    chapter_number  INTEGER,                      -- 仅 M12-M14 使用
    version         INTEGER NOT NULL DEFAULT 1,

    -- Prompt 三层结构
    prompt_system   TEXT NOT NULL,
    prompt_context  TEXT NOT NULL,
    prompt_task     TEXT NOT NULL,
    full_messages   JSONB NOT NULL,                -- OpenAI messages 格式

    -- 模型配置
    model           VARCHAR(100) NOT NULL,
    temperature     NUMERIC(3,2) NOT NULL,
    max_tokens      INTEGER NOT NULL,
    top_p           NUMERIC(3,2) DEFAULT 1.0,
    seed            INTEGER,

    -- 执行结果
    raw_output      TEXT NOT NULL,
    parsed_output   JSONB,
    success         BOOLEAN NOT NULL DEFAULT TRUE,
    error_message   TEXT,

    -- 执行指标
    prompt_tokens   INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens    INTEGER NOT NULL DEFAULT 0,
    latency_ms      INTEGER NOT NULL DEFAULT 0,
    cost_yuan       NUMERIC(10,4) NOT NULL DEFAULT 0,
    retries_count   SMALLINT NOT NULL DEFAULT 0,

    -- 模板信息
    template_name   VARCHAR(200),                  -- Jinja2 模板文件名

    -- 自定义 Prompt 标记
    is_custom_prompt BOOLEAN NOT NULL DEFAULT FALSE,

    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 按引擎+章节查 Trace 列表
CREATE INDEX idx_trace_engine
    ON engine_trace(project_id, engine_id, chapter_number, version DESC);

-- 按项目查最新执行
CREATE INDEX idx_trace_project
    ON engine_trace(project_id, created_at DESC);

-- ============================================================
-- 自定义 Prompt 模板（项目级覆盖）
-- ============================================================
CREATE TABLE prompt_template_override (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    engine_id       VARCHAR(50) NOT NULL,
    prompt_system   TEXT,
    prompt_context  TEXT,
    prompt_task     TEXT,
    model_config    JSONB DEFAULT '{}',            -- { model, temperature, maxTokens }
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_by      UUID REFERENCES "user"(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (project_id, engine_id)
);
```

---

## 3. pgvector 向量索引设计

### 3.1 向量维度

使用阿里云百炼 `text-embedding-v4`，默认 **1024 维**。

### 3.2 索引类型选择

| 数据规模 | 推荐索引 | 参数 | 召回率 |
|---------|---------|------|--------|
| <10 万条 | 精确搜索（无索引） | - | 100% |
| 10-100 万条 | **IVFFlat** | lists=100 | ~95% |
| >100 万条 | **HNSW** | m=16, ef_construction=200 | ~98% |

```sql
-- POC/MVP 阶段（<100万事实）
CREATE INDEX idx_fact_embedding
    ON fact_store USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- 生产阶段（>100万事实，迁移到 HNSW）
-- DROP INDEX idx_fact_embedding;
-- CREATE INDEX idx_fact_embedding
--     ON fact_store USING hnsw (embedding vector_cosine_ops)
--     WITH (m = 16, ef_construction = 200);
```

### 3.3 查询示例

```sql
-- RAG 检索：找最相关的 20 条事实
SELECT id, content, fact_type, chapter_number,
       1 - (embedding <=> $1::vector) AS similarity
FROM fact_store
WHERE project_id = $2
  AND is_active = TRUE
ORDER BY embedding <=> $1::vector
LIMIT 20;
```

---

## 4. Redis 键设计

| 键模式 | 数据类型 | TTL | 用途 |
|--------|---------|-----|------|
| `session:{userId}` | STRING (JWT payload) | 24h | 用户会话 |
| `project:{projectId}:setting:{engineId}` | STRING (JSON) | 1h | 引擎设定缓存 |
| `project:{projectId}:char_state:{charId}:latest` | HASH | 30min | 角色最新状态快照 |
| `project:{projectId}:facts:recent50` | ZSET (score=chapter) | 10min | 最近 50 章事实热缓存 |
| `project:{projectId}:foreshadow:active` | SET (foreshadow IDs) | 10min | 活跃伏笔 ID 集合 |
| `project:{projectId}:chapter:{num}:lock` | STRING (lockId) | 5min | 章节生成分布式锁 |
| `task:queue:{engineId}` | LIST | - | 引擎任务队列 |
| `task:{taskId}:status` | HASH | 1h | 任务执行状态 |
| `cost:daily:{projectId}` | STRING (float) | 48h | 每日成本累计 |

---

## 5. 索引策略

### 5.1 核心查询场景与索引匹配

| 查询场景 | 涉及表 | 使用索引 | 期望响应 |
|---------|--------|---------|---------|
| 获取项目章节列表 | chapter_content | idx_chapter_content_current | <50ms |
| 获取角色最新状态 | character_state | idx_character_state_latest | <20ms |
| RAG 向量检索 Top20 | fact_store | idx_fact_embedding | <200ms |
| 获取引擎 Trace 列表 | engine_trace | idx_trace_engine | <50ms |
| 按实体名查事实 | fact_store | idx_fact_entities (GIN) | <100ms |
| 获取活跃伏笔 | foreshadowing | idx_foreshadow_active | <30ms |
| 获取质量报告 | quality_report | idx_quality_report_chapter | <30ms |

### 5.2 全文检索

```sql
-- 章节正文全文检索（中文需要 pg_jieba 或 zhparser 扩展）
ALTER TABLE chapter_content ADD COLUMN content_tsv tsvector;

CREATE INDEX idx_chapter_content_fts
    ON chapter_content USING GIN (content_tsv);

-- 更新触发器
CREATE OR REPLACE FUNCTION update_chapter_tsv()
RETURNS trigger AS $$
BEGIN
    NEW.content_tsv := to_tsvector('simple', NEW.content);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_chapter_content_tsv
    BEFORE INSERT OR UPDATE ON chapter_content
    FOR EACH ROW EXECUTE FUNCTION update_chapter_tsv();
```

---

## 6. 数据库迁移策略

### 6.1 工具选型

使用 **Alembic**（Python SQLAlchemy 生态）：

```
src/
└── migrations/
    ├── alembic.ini
    ├── env.py
    └── versions/
        ├── 001_initial_schema.py
        ├── 002_add_engine_trace.py
        └── ...
```

### 6.2 迁移规范

| 规则 | 说明 |
|------|------|
| 命名 | `{序号}_{描述}.py`，如 `003_add_pgvector_hnsw.py` |
| 向后兼容 | 新增列必须有 DEFAULT 值，不得删除在用列 |
| 大表变更 | 使用 `CREATE INDEX CONCURRENTLY` 避免锁表 |
| 数据迁移 | 与 DDL 迁移分开，标注 `data_migration` |
| 回滚 | 每个迁移必须有 `downgrade()` |
| CI 检查 | 合并前自动执行 `alembic check` |

### 6.3 阶段性迁移计划

| 阶段 | 存储 | 迁移策略 |
|------|------|---------|
| POC | SQLite | 无需迁移，单文件 |
| MVP | RDS PostgreSQL | 首次部署使用 `alembic upgrade head` |
| 生产 | RDS PostgreSQL 高可用 | 滚动迁移 + 主从切换 |

---

## 7. 分区与归档策略

### 7.1 fact_store 按项目分区

当单项目事实量超过 100 万条时，按 `project_id` 进行哈希分区：

```sql
-- 未来需要时启用
CREATE TABLE fact_store_partitioned (
    LIKE fact_store INCLUDING ALL
) PARTITION BY HASH (project_id);

CREATE TABLE fact_store_p0 PARTITION OF fact_store_partitioned
    FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE fact_store_p1 PARTITION OF fact_store_partitioned
    FOR VALUES WITH (MODULUS 4, REMAINDER 1);
-- ...
```

### 7.2 engine_trace 按时间归档

Trace 数据增长最快（每次引擎调用一条），30 天前的 Trace 归档到冷存储：

```sql
-- 归档策略：每日定时任务
-- 1. 将 30 天前的 trace 导出到 OSS（Parquet 格式）
-- 2. 删除 PostgreSQL 中已归档的行
-- 3. 保留最新 5 个版本的 trace 不归档（用于 Prompt 调试面板的版本历史）
```

---

## 8. 连接池与性能调优

### 8.1 连接池配置

```python
# FastAPI + SQLAlchemy async
DATABASE_URL = "postgresql+asyncpg://user:pass@host:5432/dbname"

engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,              # 常驻连接数
    max_overflow=10,           # 突发额外连接
    pool_timeout=30,           # 获取连接超时（秒）
    pool_recycle=3600,         # 连接回收周期（秒）
    pool_pre_ping=True,        # 使用前检测连接有效性
)
```

### 8.2 RDS 实例规格建议

| 阶段 | 规格 | CPU | 内存 | 存储 | 月成本估算 |
|------|------|-----|------|------|----------|
| POC | 基础版 2C4G | 2 核 | 4 GB | 50 GB SSD | ~¥200/月 |
| MVP | 高可用 4C8G | 4 核 | 8 GB | 200 GB SSD | ~¥800/月 |
| 生产 | 高可用 8C32G | 8 核 | 32 GB | 500 GB SSD | ~¥3,000/月 |

### 8.3 关键性能指标

| 操作 | 目标响应时间 | 优化手段 |
|------|-----------|---------|
| 单章生成写入（M13） | <100ms | 异步写入 + 批量 INSERT |
| RAG 向量检索 Top20 | <200ms | pgvector 索引 + 预过滤 |
| 事实回写（M14） | <50ms | 批量 UPSERT |
| 角色状态查询 | <20ms | Redis 缓存 + 索引 |
| Trace 列表查询 | <50ms | 索引 + 分页 |

---

## 9. ER 关系图（简化版）

```
user ──1:N──> project
                │
    ┌───────────┼───────────────────────────────┐
    │           │           │           │       │
    ▼           ▼           ▼           ▼       ▼
engine_setting  volume    character   timeline  foreshadowing
    │                       │         _event
    │                       │
    │                       ▼
    │              character_state
    │
    ├──────────────────────────────────────────┐
    │                                          │
    ▼                                          ▼
chapter_spec ──> chapter_content ──> quality_report
                       │
                       ▼
                  fact_store (embedding)
                       │
                       ▼
                  engine_trace
                       │
                       ▼
              prompt_template_override
```
