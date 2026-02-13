# 数据流设计

> **版本**: 1.0.0
> **最后更新**: 2026-02-06
> **相关文档**: [PRD](../PRD.md) | [Multi-Agent架构](../architecture/Multi-Agent-Architecture.md)

---

## 目录

- [1. 数据对象定义](#1-数据对象定义)
- [2. 模块间数据流](#2-模块间数据流)
- [3. 数据转换规则](#3-数据转换规则)
- [4. 数据同步机制](#4-数据同步机制)
- [5. 数据存储策略](#5-数据存储策略)

---

## 1. 数据对象定义

### 1.1 核心数据对象（复用PRD）

#### ProjectConfig

```typescript
interface ProjectConfig {
  // 基本信息输出
  id: string;                    // 项目唯一标识
  name: string;                  // 项目名称
  genre: Genre;                  // 题材类型
  createdAt: Date;               // 创建时间
  updatedAt: Date;               // 更新时间

  // 受众配置
  targetAudience: AudienceProfile;

  // 篇幅配置
  scale: ScaleConfig;

  // 约束配置
  restrictions: RestrictionConfig;

  // 风格配置
  style: StyleConfig;
}

enum Genre {
  FANTASY = '玄幻',           // 东方玄幻
  XIANXIA = '仙侠',           // 仙侠
  XIUZHEN = '修真',           // 修真
  ISEKAI = '异世界'           // 异世界
}

interface AudienceProfile {
  ageRange: '13-18' | '18-35' | '35+';  // 年龄段
  gender: 'male' | 'female' | 'all';     // 性别倾向
  readingHabits?: string;                 // 阅读偏好描述
}

interface ScaleConfig {
  totalChapters: number;        // 总章数（默认2000）
  wordsPerChapter: number;      // 每章字数（默认3000）
  chaptersPerDay: number;       // 日更章数（默认2）
}

interface RestrictionConfig {
  political: boolean;           // 禁止政治敏感
  religious: boolean;           // 禁止宗教争议
  violent: boolean;             // 禁止过度暴力
  custom?: string[];            // 自定义禁区
}

interface StyleConfig {
  tone: string;                 // 基调（如"爽文节奏"）
  darkness: string;             // 黑暗程度
  pace: string;                 // 节奏风格
}
```

**使用场景**:
- M01输出，作为M02-M07的输入
- 存储在关系数据库，作为项目主配置

#### StoryCore

```typescript
interface StoryCore {
  projectId: string;            // 关联项目

  // 核心母题
  centralTheme: string;         // 终极哲学命题

  // 核心冲突
  coreConflict: {
    protagonist: string;        // 主角
    antagonist: string;         // 反派/对手
    nature: string;             // 冲突性质
  };

  // 主角弧光
  protagonistArc: {
    startingState: string;      // 起点状态
    endingState: string;        // 终点状态
    motivation: string[];       // 动机演变（5个阶段）
  };

  // 最终BOSS
  finalBoss: {
    type: string;               // BOSS类型
    powerLevel: string;         // 战力等级
  };

  // 推动力引擎
  driveEngine: DriveEngineStage[];
}

interface DriveEngineStage {
  stage: number;                // 阶段编号（1-5）
  name: string;                 // 阶段名称
  chapterRange: [number, number]; // 章节范围
  description: string;          // 阶段描述
}
```

**使用场景**:
- M02输出，作为M03、M08的输入
- 决定整个故事的核心走向

#### WorldRules

```typescript
interface WorldRules {
  projectId: string;            // 关联项目

  // 天地法则
  heavenlyLaws: HeavenlyLaw[];

  // 因果规则
  karmaRules: KarmaRule[];

  // 寿命规则
  lifespanRules: LifespanRule[];

  // 资源规则
  resourceRules: ResourceRule[];

  // 空间规则
  spaceRules: SpaceRule[];

  // 禁止事项
  prohibitions: Prohibition[];
}

interface HeavenlyLaw {
  name: string;                 // 法则名称
  description: string;          // 描述
  powerSource: string;          // 力量来源
  limitations: string[];        // 限制条件
}

interface KarmaRule {
  name: string;
  description: string;
  causeEffect: string;          // 因果关系
  consequences: string[];       // 后果
}

interface LifespanRule {
  realm: string;                // 境界
  baseLifespan: number;         // 基础寿命（年）
  perLevelBonus: number;        // 每小层加成
  maxLifespan: number;          // 最大寿命
}
```

**使用场景**:
- M03输出，作为M04、M05的输入
- 定义世界运行的基本规则

#### CultivationSystem

```typescript
interface CultivationSystem {
  projectId: string;            // 关联项目

  // 境界体系
  realms: CultivationRealm[];

  // 成长节奏
  progressionSchedule: ProgressionMilestone[];

  // 突破条件
  breakthroughConditions: BreakthroughCondition[];
}

interface CultivationRealm {
  name: string;                 // 境界名称
  level: number;                // 境界层级
  subLevels?: string[];         // 小层（初期/中期/后期/圆满）
  baseLifespan: number;         // 基础寿命
  breakthroughAt: number;       // 预计突破章节
  powerMultiplier: number;      // 战力倍数
  specialAbilities?: string[];  // 特殊能力
}

interface ProgressionMilestone {
  chapter: number;              // 章节号
  realm: string;                // 目标境界
  subLevel?: string;            // 小层
  eventType: 'breakthrough' | 'enlightenment' | 'adventure';
}
```

**使用场景**:
- M04输出，作为M05、M06、M07、M08的输入
- 定义升级体系和成长节奏

---

### 1.2 扩展数据对象

#### FactionSystem (M07输出)

```typescript
interface FactionSystem {
  projectId: string;

  // 势力列表
  factions: Faction[];

  // 势力关系
  relationships: FactionRelationship[];

  // 地理分布
  geography: GeographyMap;
}

interface Faction {
  id: string;
  name: string;
  type: 'sect' | 'family' | 'empire' | 'demon' | 'cult';
  strength: number;             // 势力强度（1-100）
  territory: string[];          // 控制区域
  resources: string[];          // 核心资源
  keyFigures: string[];         // 关键人物ID
}
```

#### Timeline (M08输出)

```typescript
interface Timeline {
  projectId: string;

  // 主线事件
  mainEvents: TimelineEvent[];

  // 人物时间线
  characterTimelines: Map<string, TimelineEvent[]>;

  // 伏笔时间线
  foreshadowingTimeline: ForeshadowingTimeline[];
}

interface TimelineEvent {
  id: string;
  chapter: number;
  title: string;
  description: string;
  type: 'plot' | 'breakthrough' | 'conflict' | 'revelation';
  participants: string[];       // 参与人物ID
  consequences: string[];       // 后续影响
}
```

#### VolumeStructure (M09输出)

```typescript
interface VolumeStructure {
  projectId: string;

  // 分卷列表
  volumes: Volume[];

  // 高潮分布
  climaxes: ClimaxPoint[];

  // 节奏控制
  pacing: PacingStrategy;
}

interface Volume {
  id: string;
  volumeNumber: number;
  name: string;
  chapterRange: [number, number];
  mainTheme: string;
  climaxChapter: number;
  wordCountGoal: number;
}
```

#### CharacterStates (M10输出)

```typescript
interface CharacterStates {
  projectId: string;

  // 所有人物状态
  characters: Map<string, CharacterState>;

  // 状态变更历史
  stateHistory: CharacterStateChange[];
}

interface CharacterState {
  id: string;
  name: string;
  currentRealm: string;
  currentLevel: string;         // 当前小层
  location: string;
  health: 'healthy' | 'injured' | 'critical' | 'dead';
  goals: string[];
  relationships: RelationshipMap;
  mentalState: string;
  inventory: string[];          // 持有物品
  lastAppearedChapter: number;
  updatedAt: Date;
}

interface RelationshipMap {
  [characterId: string]: {
    type: 'friend' | 'enemy' | 'mentor' | 'rival' | 'neutral';
    level: number;              // 关系强度（-100 to 100）
    description: string;
  };
}
```

#### ForeshadowingPlan (M11输出)

```typescript
interface ForeshadowingPlan {
  projectId: string;

  // 伏笔列表
  foreshadowings: Foreshadowing[];

  // 回收计划
  resolutionPlan: Map<string, ResolutionPlan>;
}

interface Foreshadowing {
  id: string;
  content: string;              // 伏笔内容
  type: 'plot' | 'character' | 'item' | 'power';
  importance: 'major' | 'minor' | 'easter_egg';
  status: 'pending' | 'planted' | 'hinted' | 'resolved';
  plantedAtChapter: number;
  plannedResolveChapter: number;
  actualResolveChapter?: number;
  relatedCharacterIds?: string[];
}
```

#### ChapterSpec (M12输出)

```typescript
interface ChapterSpec {
  projectId: string;
  chapterNumber: number;

  // 基本信息
  title: string;
  targetWordCount: number;

  // 剧情要求
  plotRequirements: {
    mainEvent: string;
    subEvents: string[];
    emotionalTone: string;
    conflictType: string;
  };

  // 人物要求
  characterRequirements: {
    appearance: string[];       // 需要出场的人物
    focus: string;              // 主要视角人物
    actions: Map<string, string[]>; // 每个人物的行动
  };

  // 伏笔要求
  foreshadowingRequirements: {
    plant: string[];            // 需要埋设的伏笔
    resolve: string[];          // 需要回收的伏笔
  };

  // 设定引用
  settingReferences: {
    locations: string[];        // 场景地点
    items: string[];            // 涉及物品
    powers: string[];           // 涉及功法/能力
  };

  // 风格要求
  styleRequirements: {
    tone: string;
    pace: 'slow' | 'medium' | 'fast';
    dialogueRatio: number;      // 对话占比（0-1）
  };
}
```

#### ChapterDraft (M13输出)

```typescript
interface ChapterDraft {
  projectId: string;
  chapterNumber: number;

  // 内容
  title: string;
  content: string;              // 章节正文（3000字）
  wordCount: number;

  // 元信息
  metadata: ChapterMetadata;

  // 引用追踪
  references: ReferenceInfo;

  // 生成信息
  generationInfo: {
    timestamp: Date;
    llmModel: string;
    tokenUsage: {
      prompt: number;
      completion: number;
    };
    retryCount: number;
  };
}

interface ChapterMetadata {
  emotions: string[];           // 情绪标签
  conflicts: ConflictInfo[];    // 冲突信息
  foreshadowing: {
    planted: string[];          // 埋设的伏笔
    resolved: string[];         // 回收的伏笔
  };
  characters: string[];          // 出场人物
  locations: string[];           // 场景地点
  summary: string;              // 章节摘要
}

interface ReferenceInfo {
  facts: string[];              // 引用的事实ID
  characters: string[];         // 引用的人物状态
  settings: string[];           // 引用的设定
}
```

#### QualityReport (M14输出)

```typescript
interface QualityReport {
  projectId: string;
  chapterNumber: number;

  // 总体评分
  overallScore: number;         // 0-10
  passed: boolean;

  // 分项评分
  dimensionScores: {
    plot: ScoreDetail;          // 剧情推进 (30%)
    character: ScoreDetail;     // 人物塑造 (25%)
    writing: ScoreDetail;       // 文笔流畅 (20%)
    foreshadowing: ScoreDetail; // 伏笔处理 (15%)
    pacing: ScoreDetail;        // 节奏控制 (10%)
  };

  // 问题列表
  issues: QualityIssue[];

  // 改进建议
  suggestions: string[];

  // 审核信息
  reviewInfo: {
    timestamp: Date;
    reviewer: 'system' | 'human';
    reviewDuration: number;     // 毫秒
  };
}

interface ScoreDetail {
  score: number;                // 0-10
  weight: number;               // 权重
  breakdown: {
    positive: string[];         // 做得好的地方
    negative: string[];         // 需要改进的地方
  };
}

interface QualityIssue {
  id: string;
  type: 'consistency' | 'logic' | 'style' | 'violation';
  severity: 'critical' | 'major' | 'minor';
  description: string;
  location?: {
    type: 'paragraph' | 'line';
    index: number;
  };
  suggestion?: string;
}
```

---

### 1.3 辅助数据对象

#### FactRecord (事实记录)

```typescript
interface FactRecord {
  id: string;
  projectId: string;
  chapter: number;
  type: 'character' | 'location' | 'event' | 'item' | 'power';
  content: string;
  embedding?: number[];         // 向量表示（用于检索）
  createdAt: Date;
  verified: boolean;            // 是否已验证
}
```

#### ChapterSummary (章节摘要)

```typescript
interface ChapterSummary {
  chapterNumber: number;
  summary: string;              // 摘要文本
  keyEvents: string[];          // 关键事件
  characterChanges: Record<string, string>; // 人物变化
  createdAt: Date;
}
```

---

## 2. 模块间数据流

### 2.1 初始化阶段数据流

**流程图**:

```mermaid
flowchart LR
    M01[M01: 项目定位] -->|ProjectConfig| M02[M02: 故事母题]
    M02 -->|StoryCore| M03[M03: 世界规则]
    M03 -->|WorldRules| M04[M04: 修炼体系]
    M04 -->|CultivationSystem| Store[(事实库)]

    style M01 fill:#e1f5ff
    style M02 fill:#e1f5ff
    style M03 fill:#e1f5ff
    style M04 fill:#e1f5ff
```

**数据传递清单**:

| 源模块 | 目标模块 | 数据对象 | 传递方式 | 用途 |
|--------|----------|----------|----------|------|
| M01 | M02 | ProjectConfig | 同步调用 | 确定故事基调 |
| M02 | M03 | ProjectConfig + StoryCore | 同步调用 | 生成世界规则 |
| M03 | M04 | WorldRules | 同步调用 | 设计修炼体系 |
| M04 | 事实库 | CultivationSystem | 存储 | 作为后续依据 |

---

### 2.2 规划阶段数据流

**流程图**:

```mermaid
flowchart LR
    M04[M04: 修炼体系] -->|CultivationSystem| M07[M07: 势力架构]
    M07 -->|FactionSystem| M08[M08: 时间轴]
    M08 -->|Timeline| M09[M09: 分卷结构]
    M09 -->|VolumeStructure| Store[(事实库)]

    style M07 fill:#fff4e1
    style M08 fill:#fff4e1
    style M09 fill:#fff4e1
```

**数据传递清单**:

| 源模块 | 目标模块 | 数据对象 | 传递方式 | 用途 |
|--------|----------|----------|----------|------|
| M04 | M07 | CultivationSystem | 同步调用 | 设计势力分布 |
| M07 | M08 | FactionSystem | 同步调用 | 规划时间线 |
| M08 | M09 | Timeline | 同步调用 | 划分篇章结构 |
| M09 | 事实库 | VolumeStructure | 存储 | 作为后续依据 |

---

### 2.3 生成阶段数据流

**流程图**:

```mermaid
flowchart TB
    M09[M09: 分卷结构] -->|VolumeStructure| M10[M10: 人物状态]
    M10 -->|CharacterStates| M12[M12: 章节规格]
    M08[M08: 时间轴] -->|Timeline| M11[M11: 伏笔系统]
    M11 -->|ForeshadowingPlan| M12
    M12 -->|ChapterSpec| M13[M13: 章节生成]
    M13 -->|ChapterDraft| M14[M14: 质量审核]
    M14 -->|通过| Publish[(发布)]
    M14 -->|不通过| M13

    style M10 fill:#e8f5e9
    style M11 fill:#e8f5e9
    style M12 fill:#e8f5e9
    style M13 fill:#e8f5e9
    style M14 fill:#ffebee
```

**数据传递清单**:

| 源模块 | 目标模块 | 数据对象 | 传递方式 | 用途 |
|--------|----------|----------|----------|------|
| M09 | M10 | VolumeStructure | 同步调用 | 生成人物状态 |
| M10 | M12 | CharacterStates | 同步调用 | 设计章节规格 |
| M08 | M11 | Timeline | 同步调用 | 规划伏笔 |
| M11 | M12 | ForeshadowingPlan | 同步调用 | 嵌入伏笔计划 |
| M12 | M13 | ChapterSpec | 同步调用 | 生成章节 |
| M13 | M14 | ChapterDraft | 同步调用 | 质量审核 |

---

### 2.4 实时数据同步

**人物状态实时同步**:

```
M13 生成章节
  │
  ├─ 检测到人物状态变化
  │
  └─> 发布 event.character_state_changed
       │
       └─> M10 订阅事件
            │
            └─> 更新 CharacterStates
                 │
                 └─> 持久化到数据库
```

**伏笔状态同步**:

```
M13 生成章节
  │
  ├─ 检测到伏笔回收
  │
  └─> 发布 event.foreshadowing_resolved
       │
       └─> M11 订阅事件
            │
            └─> 更新 ForeshadowingPlan
                 │
                 └─> 持久化到数据库
```

---

## 3. 数据转换规则

### 3.1 格式转换规范

#### TypeScript ↔ Python 类型映射

| TypeScript | Python | 说明 |
|------------|--------|------|
| string | str | 基本字符串 |
| number | int \| float | 整数或浮点数 |
| boolean | bool | 布尔值 |
| Array<T> | List[T] | 列表 |
| Map<K, V> | Dict[K, V] | 字典 |
| enum | Enum | 枚举 |
| interface | pydantic BaseModel | 数据模型 |
| Date | datetime | 日期时间 |

#### JSON 序列化规则

```typescript
// 序列化
function serialize(obj: any): string {
  return JSON.stringify(obj, (key, value) => {
    if (value instanceof Date) {
      return value.toISOString();
    }
    if (value instanceof Map) {
      return Object.fromEntries(value);
    }
    return value;
  });
}

// 反序列化
function deserialize(json: string): any {
  return JSON.parse(json, (key, value) => {
    if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
      return new Date(value);
    }
    return value;
  });
}
```

### 3.2 数据校验规则

#### 输入校验

```python
from pydantic import BaseModel, Field, validator

class ProjectConfigInput(BaseModel):
    genre: str = Field(..., regex='^(玄幻|仙侠|修真|异世界)$')
    target_audience: AudienceProfile
    scale: ScaleConfig

    @validator('scale')
    def validate_scale(cls, v):
        if v.total_chapters < 100 or v.total_chapters > 5000:
            raise ValueError('章数必须在100-5000之间')
        if v.words_per_chapter < 1000 or v.words_per_chapter > 10000:
            raise ValueError('每章字数必须在1000-10000之间')
        return v
```

#### 输出校验

```python
class ProjectConfigOutput(BaseModel):
    id: str = Field(..., regex='^proj_[a-z0-9]{16}$')
    genre: Genre
    created_at: datetime

    class Config:
        schema_extra = {
            'example': {
                'id': 'proj_1a2b3c4d5e6f7g8h',
                'genre': Genre.FANTASY,
                'created_at': '2026-02-06T10:00:00Z'
            }
        }
```

### 3.3 数据版本管理

#### 版本号规则

```
data_<type>_v<major>_<minor>_<patch>
```

**示例**:
- `data_project_config_v1_0_0` - 初始版本
- `data_project_config_v1_1_0` - 新增字段
- `data_project_config_v1_1_1` - Bug修复

#### 向后兼容策略

```python
def migrate(old_data: dict, from_version: str, to_version: str) -> dict:
    """数据迁移函数"""
    if from_version == 'v1_0_0' and to_version == 'v1_1_0':
        # 添加新字段
        old_data['new_field'] = default_value
        return old_data
    # ...
```

---

## 4. 数据同步机制

### 4.1 实时同步 (人物状态)

**场景**: M13生成章节后，人物状态可能发生变化

**同步流程**:

```typescript
// M13 检测到人物状态变化
if (characterStateChangeDetected) {
  // 发布事件
  await eventBus.publish('character_state_changed', {
    projectId: this.projectId,
    chapterNumber: this.chapterNumber,
    characterId: characterId,
    oldState: oldState,
    newState: newState,
    changeType: 'realm_upgrade' | 'location_change' | 'status_change',
    timestamp: new Date()
  });
}

// M10 订阅事件
eventBus.subscribe('character_state_changed', async (event) => {
  // 更新人物状态
  await this.updateCharacterState(event.characterId, event.newState);

  // 持久化
  await this.repository.save(event.characterId, event.newState);
});
```

**同步保证**:
- 顺序保证: 同一人物的状态变更按顺序处理
- 幂等性: 重复事件不会导致状态混乱
- 事务性: 状态更新和持久化原子性

### 4.2 批量同步 (设定库)

**场景**: 每100章进行全量设定校验

**同步流程**:

```typescript
// 触发全量同步
async function syncAllSettings(projectId: string, endChapter: number) {
  // 1. 收集所有事实记录
  const facts = await factRepository.query({
    projectId,
    chapter: { $lte: endChapter }
  });

  // 2. 批量生成向量
  const embeddings = await embeddingService.batchGenerate(facts);

  // 3. 批量更新向量库
  await vectorDb.upsert(embeddings);

  // 4. 更新关系数据库
  await relationDb.bulkUpdate(facts);

  // 5. 生成同步报告
  return {
    totalFacts: facts.length,
    syncedFacts: embeddings.length,
    failedFacts: facts.length - embeddings.length
  };
}
```

### 4.3 事件触发同步

**事件定义**:

| 事件名 | 发布者 | 订阅者 | 触发条件 |
|--------|--------|--------|----------|
| `project.created` | M01 | M02-M04 | 新项目创建 |
| `story_core.generated` | M02 | M03 | 故事核心生成 |
| `world_rules.generated` | M03 | M04 | 世界规则生成 |
| `character_state_changed` | M13 | M10 | 人物状态变化 |
| `foreshadowing_resolved` | M13 | M11 | 伏笔回收 |
| `chapter.published` | M14 | All | 章节发布 |
| `validation.failed` | M14 | M13 | 质量审核不通过 |

---

## 5. 数据存储策略

### 5.1 存储架构

```mermaid
flowchart TB
    subgraph 应用层
        App[应用服务]
    end

    subgraph 数据访问层
        ORM[ORM/ODM]
        VectorClient[向量库客户端]
    end

    subgraph 存储层
        PG[(PostgreSQL + pgvector)]
        Vector[(向量数据库)]
        FS[(文件存储)]
    end

    App --> ORM
    App --> VectorClient
    ORM --> PG
    VectorClient --> Vector
    App --> FS
```

### 5.2 存储分片策略

| 数据类型 | 存储位置 | 格式 | 保留策略 | 分片键 |
|----------|----------|------|----------|--------|
| 项目配置 | PostgreSQL | JSON | 永久 | project_id |
| 事实记录 | PostgreSQL | JSON + 向量 | 永久 | project_id, chapter |
| 人物状态 | PostgreSQL | JSONB | 永久 | project_id, character_id |
| 伏笔记录 | PostgreSQL | JSONB | 永久 | project_id, foreshadowing_id |
| 章节正文 | 文件存储 | Markdown | 永久 | project_id, chapter |
| 向量索引 | 向量数据库 | Float[] | 永久 | project_id |
| 临时数据 | Redis | Hash | 24小时 | session_id |

### 5.3 数据生命周期

```
[创建] → [验证] → [存储] → [索引] → [检索] → [更新] → [归档]
   │         │         │         │         │         │         │
   │         │         │         │         │         │         │
   ▼         ▼         ▼         ▼         ▼         ▼         ▼
 瞬时      实时      持久      延迟      按需      定期      长期
```

| 阶段 | 时间 | 操作 | 存储 |
|------|------|------|------|
| 创建 | 瞬时 | 内存对象 | 内存 |
| 验证 | 实时 | 数据校验 | 内存 |
| 存储 | 立即 | 持久化 | PostgreSQL |
| 索引 | 延迟(1-5s) | 向量化 | 向量库 |
| 检索 | 按需 | 查询 | PostgreSQL + 向量库 |
| 更新 | 定期 | 版本管理 | PostgreSQL |
| 归档 | 长期 | 冷存储 | S3/Glacier |

### 5.4 备份与恢复

#### 备份策略

| 数据类型 | 备份频率 | 保留期 | 备份方式 |
|----------|----------|--------|----------|
| 项目配置 | 实时 | 永久 | 主从复制 |
| 事实记录 | 每章 | 永久 | 增量备份 |
| 章节正文 | 每章 | 永久 | 对象存储版本 |
| 向量索引 | 每天 | 30天 | 全量备份 |

#### 恢复策略

```python
class DataRecoveryService:
    async def restore_project(self, project_id: str, version: str):
        # 1. 恢复项目配置
        config = await self.backup.get_config(project_id, version)

        # 2. 恢复事实记录
        facts = await self.backup.get_facts(project_id, version)

        # 3. 恢复章节正文
        chapters = await self.backup.get_chapters(project_id, version)

        # 4. 重建向量索引
        await self.vector_db.rebuild(project_id, facts)

        return {
            'config': config,
            'facts': len(facts),
            'chapters': len(chapters)
        }
```

---

**文档版本**: 1.0.0
**维护者**: 架构组
**最后审核**: 2026-02-06
