# 05 RAG 与记忆架构

> 以三层记忆架构保障 2000 章长篇一致性，细节参考 RAG 技术文档。

---

## 1. 三层记忆架构

- **L1 硬约束（Hard Constraints）**
  - 世界规则、境界表、主角快照、禁用词表
  - 始终注入
- **L2 热缓存（Hot Cache）**
  - 近 50 章事实、当前卷大纲、活跃角色
  - 按章注入
- **L3 冷检索（Cold Retrieval）**
  - 全量事实库、角色全履历、历史章节
  - 按需检索

详见 [docs/architecture/RAG-Technical-Design.md](docs/architecture/RAG-Technical-Design.md)。

---

## 2. 事实库治理

### 2.1 FactDecayManager

- 目标：减少无效旧事实对当前章节的干扰
- 策略：将过期事实归档或降权

### 2.2 FactMerger

- 目标：合并同一实体的多条事实
- 策略：以“最新事实”为主，保留历史记录

---

## 3. 结构化检索优先级

| 查询类型 | 优先方式 | 说明 |
|---|---|---|
| 数值/状态 | SQL | 境界、状态快照必须准确 |
| 时间线 | SQL | 事件需要精确定位 |
| 模糊语义 | 向量检索 | 角色性格、风格参考 |
| 跨章关系 | SQL + 向量 | 联合召回 |

---

## 4. 里程碑校验

- 每 100 章触发一次全量一致性检查
- 输出“跨 100 章冲突报告”

---

## 5. 性能与成本

- L1/L2 缓存显著降低 LLM token 消耗
- L3 冷检索仅在必要时触发
- 避免向量库成为唯一真相

---

## 6. 接口落点

- 生成引擎调用：见 [docs/modules/M13-chapter-generation/implementation.md](docs/modules/M13-chapter-generation/implementation.md)
- 数据模型：见 [docs/technical/02-Data-Model.md](docs/technical/02-Data-Model.md)
- 运维指标接口：`GET /metrics/projects/{project_id}` 与 `GET /rag/metrics?project_id=...`
