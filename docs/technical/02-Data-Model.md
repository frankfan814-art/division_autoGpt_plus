# 02 数据模型与存储规范

> 本文为工程级数据模型规范，总结自各模块 data-model 文档与 RAG 设计。
> 详细字段以对应模块 data-model.md 为准。

---

## 1. 数据分层

- **L1 硬约束层**：世界规则、境界表、主角快照、禁用词表
- **L2 热缓存层**：近 50 章事实、活跃角色状态、当前卷大纲
- **L3 冷检索层**：全量事实库、历史章节索引、角色全履历

详见 [docs/architecture/RAG-Technical-Design.md](docs/architecture/RAG-Technical-Design.md)。

---

## 2. 核心实体（概念级）

### 2.1 Project

- `project_id`
- `title`
- `genre`
- `target_chapters`
- `created_at`

### 2.2 CharacterState（角色状态）

来源：M10 人物状态模块

- `character_id`
- `name`
- `realm` / `sub_realm`
- `location`
- `health_status`
- `techniques[]`
- `inventory[]`
- `last_appeared_chapter`

### 2.3 FactStore（事实库）

来源：RAG 技术方案、M10/M11/M12/M13 事实回写

- `fact_id`
- `project_id`
- `chapter`
- `fact_type`（event / state / relation / location）
- `entities[]`（角色/地点/物品）
- `content`
- `is_active`
- `created_at`

### 2.4 Foreshadowing（伏笔）

来源：M11 伏笔系统

- `foreshadow_id`
- `summary`
- `status`（planted / pending / resolved）
- `related_chapters[]`
- `resolution_chapter`

### 2.5 TimelineEvent（时间线事件）

来源：M08 时间轴

- `event_id`
- `chapter`
- `summary`
- `impact_level`
- `participants[]`

### 2.6 ChapterSpec（章节规格）

来源：M12 章节规格

- `chapter_number`
- `title`
- `outline`
- `retrieval_keys[]`
- `required_foreshadowings[]`

### 2.7 ChapterContent（章节内容）

来源：M13 章节生成

- `chapter_number`
- `content`
- `word_count`
- `skeleton`（stage-1 JSON）
- `metadata`（情绪/冲突/引用清单等）

### 2.8 QualityReport（质量报告）

来源：M14 质量审核

- `chapter_number`
- `scores`（plot/character/writing/foreshadowing/pacing）
- `consistency_check`（conflicts / conflictRate / hasCritical）
- `decision`（approve/rewrite/manual_review）
- `feedback`

---

## 3. 关系与约束

- **角色状态 ↔ 事实库**：事实库提供“历史事实”，角色状态提供“当前快照”。
- **伏笔 ↔ 章节规格**：章节规格必须声明本章需推进/回收的伏笔。
- **时间线 ↔ 章节内容**：章节内容必须回写关键事件到时间线。
- **质量报告 ↔ 章节内容**：每章生成后必须生成质量报告并决定是否重写。

---

## 4. 数据一致性规则（摘录）

- 角色境界不得倒退（除非出现突破事件）
- 已死亡角色不得无故出现
- 未习得功法不得使用
- 已消耗物品不得再次使用

规则引擎详见 [docs/modules/M14-quality-review/implementation.md](docs/modules/M14-quality-review/implementation.md)。

---

## 5. 数据版本与回滚建议

- 事实库与章节内容均需保留历史版本
- 质量审核“重写循环”最多 3 次，超过则进入人工复核队列
- 回滚以“章节号”为粒度，不跨章节回滚

---

## 6. 数据模型来源指引

| 模块 | 数据模型文档 |
|---|---|
| M03 世界规则 | docs/modules/M03-world-rules/data-model.md |
| M08 时间轴 | docs/modules/M08-timeline/data-model.md |
| M10 人物状态 | docs/modules/M10-character-state/data-model.md |
| M11 伏笔系统 | docs/modules/M11-foreshadowing/data-model.md |
| M12 章节规格 | docs/modules/M12-chapter-spec/data-model.md |
| M13 章节生成 | docs/modules/M13-chapter-generation/data-model.md |
| M14 质量审核 | docs/modules/M14-quality-review/data-model.md |
