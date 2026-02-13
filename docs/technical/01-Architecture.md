# 01 架构与模块地图

> 目标：以“可实现”的方式描述系统结构、引擎责任边界、依赖关系与调用拓扑。

---

## 1. 系统目标与核心闭环

系统核心闭环：**规划 → 生成 → 审核 → 迭代**。详细目标与指标请见 [docs/PRD.md](docs/PRD.md)。

```
规划层（M01-M12） → 生成层（M13） → 审核层（M14） → 迭代（回写状态/伏笔/事实库）
```

---

## 2. 核心引擎清单与职责边界

| 引擎ID | 模块 | 责任边界 | 上游依赖 | 下游输出 |
|---|---|---|---|---|
| engine.project-position | M01 项目定位 | 目标受众、题材、商业约束 | - | 主题定位约束 |
| engine.story-theme | M02 故事母题 | 主题/冲突/母题 | M01 | 故事母题结构 |
| engine.world-rules | M03 世界规则 | 世界观规则/边界 | M01,M02 | 世界规则集 |
| engine.cultivation-system | M04 修炼体系 | 境界/功法/成长结构 | M03 | 修炼体系结构 |
| engine.golden-finger | M05 金手指 | 主角外挂设定 | M03,M04 | 金手指约束 |
| engine.artifacts | M06 功法法宝 | 功法/法宝库 | M04 | 功法法宝清单 |
| engine.faction | M07 势力结构 | 阵营/组织 | M04 | 势力树 |
| engine.timeline | M08 时间轴 | 大事件/时间线 | M04,M07 | 主线时间轴 |
| engine.volume-structure | M09 分卷结构 | 卷结构与阶段推进 | M04,M08 | 分卷结构 |
| engine.character-state | M10 人物状态 | 角色状态机/快照 | M07,M09 | 角色状态库 |
| engine.foreshadowing | M11 伏笔系统 | 伏笔埋设/回收 | M08,M09 | 伏笔库 |
| engine.chapter-spec | M12 章节规格 | 章节目标/场景/推进 | M09,M11 | 章节规格 |
| engine.chapter-generation | M13 章节生成 | 两阶段生成正文 | M10,M11,M12 | 正文与元信息 |
| engine.quality-review | M14 质量审核 | 双轨校验+重写决策 | M13 | 审核报告 |

> 说明：M09a 为“整体大纲扩展模块”，不独立成引擎，但其数据被 M09/M12 使用。

---

## 3. 编排器与任务模型

编排器负责跨引擎的执行顺序、依赖验证、失败重试与状态回写。职责与状态模型详见
[docs/architecture/Multi-Agent-Architecture.md](docs/architecture/Multi-Agent-Architecture.md)。

### 3.1 任务对象（概念级）

```
EngineTask
- taskId
- engineId
- input
- dependencies
- retryPolicy
- traceId
```

### 3.2 引擎输出对象（概念级）

```
EngineResult
- success
- output
- errors
- metrics
```

---

## 4. 运行拓扑（逻辑视图）

```
                 ┌─────────────── Orchestrator ────────────────┐
                 │                                                │
                 │ 规划层 (M01-M12) → 生成层 (M13) → 审核层 (M14) │
                 │                                                │
                 └───────────────────────────────────────────────┘
                                │
                                ▼
                  状态回写（M10/M11/事实库/时间线）
```

---

## 5. 技术栈与实施阶段（来自 PRD）

### 5.1 POC 阶段（最小可行）

- Python 3.11+
- SQLite
- OpenAI SDK（直连）
- LangGraph（仅编排）
- Click CLI

### 5.2 MVP 阶段

- PostgreSQL + pgvector
- Redis
- FastAPI
- 简化前端（可选）

### 5.3 生产阶段

- PostgreSQL + pgvector
- Redis + 队列（如 Celery/RQ）
- 多模型路由与成本监控
- 可观测性与告警

> 分阶段技术栈策略详见 [docs/PRD.md](docs/PRD.md)。

---

## 6. 关键约束

- **一致性目标**：设定冲突率 < 1%
- **成本目标**：每章 < $0.5（建议通过两阶段生成降低成本）
- **吞吐目标**：支持并行流水线，避免串行瓶颈

---

## 7. 与其他技术文档的映射

- 章节生成流水线 → [docs/technical/04-Pipeline.md](docs/technical/04-Pipeline.md)
- RAG 与记忆架构 → [docs/technical/05-RAG-Memory.md](docs/technical/05-RAG-Memory.md)
- 双轨校验 → [docs/technical/06-Quality-Review.md](docs/technical/06-Quality-Review.md)
- 数据模型 → [docs/technical/02-Data-Model.md](docs/technical/02-Data-Model.md)
- API 约定 → [docs/technical/03-API.md](docs/technical/03-API.md)
