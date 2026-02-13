# 数据模型

## 1.1 核心数据结构

### TimelineEvent

```typescript
interface TimelineEvent {
  id: string;                    // 事件唯一标识 (格式: E-XXX)
  type: EventType;               // 事件类型
  name: string;                  // 事件名称 (2-20字符)
  description: string;           // 事件描述 (10-500字符)

  // 时间/位置信息
  chapter: number;               // 发生章节 (1-2000)
  approximateChapter: number;    // 预计章节（可调整）
  location?: string;             // 发生地点

  // 事件属性
  importance: ImportanceLevel;   // 重要程度
  impact: string[];              // 影响的角色/势力ID列表

  // 关联信息
  relatedEvents?: string[];      // 相关事件ID
  prerequisites?: string[];      // 前置事件ID

  // 状态
  status: EventStatus;           // 事件状态

  // 元信息
  createdAt: string;             // ISO 8601格式
  updatedAt: string;             // ISO 8601格式
}

type EventType = 'breakthrough' | 'battle' | 'discovery' | 'relationship' | 'conflict';
type ImportanceLevel = 'critical' | 'major' | 'minor';
type EventStatus = 'planned' | 'occurred' | 'adjusted' | 'cancelled';
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 验证规则 | 说明 |
|------|------|------|--------|----------|------|
| id | string | 是 | - | 格式: E-\d{3} | 唯一标识 |
| type | EventType | 是 | - | 枚举值 | 事件类型 |
| name | string | 是 | - | 2-20字符 | 事件名称 |
| description | string | 是 | - | 10-500字符 | 详细描述 |
| chapter | number | 是 | - | 1-2000 | 精确章节号 |
| approximateChapter | number | 否 | chapter | 1-2000 | 估算章节 |
| location | string | 否 | null | 最多50字符 | 发生地点 |
| importance | ImportanceLevel | 是 | major | 枚举值 | 重要程度 |
| impact | string[] | 是 | [] | 非空 | 影响对象ID |
| relatedEvents | string[] | 否 | [] | 有效ID | 相关事件 |
| prerequisites | string[] | 否 | [] | 有效ID | 前置事件 |
| status | EventStatus | 是 | planned | 枚举值 | 当前状态 |

---

### MasterTimeline

```typescript
interface MasterTimeline {
  id: string;                    // 时间轴ID
  projectId: string;             // 项目ID
  events: TimelineEvent[];       // 事件列表
  milestones: Milestone[];       // 里程碑列表
  phaseTransitions: PhaseTransition[];  // 阶段转换
  metadata: TimelineMetadata;    // 元数据
  version: number;               // 版本号
  createdAt: string;             // 创建时间
  updatedAt: string;             // 更新时间
}

interface TimelineMetadata {
  totalEvents: number;           // 事件总数
  chapterRange: [number, number];  // 章节范围 [起始, 结束]
  estimatedChapters: number;     // 预估章节数
  generatedAt: string;           // 生成时间
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 验证规则 | 说明 |
|------|------|------|--------|----------|------|
| id | string | 是 | - | UUID格式 | 时间轴ID |
| projectId | string | 是 | - | 非空 | 所属项目 |
| events | TimelineEvent[] | 是 | [] | 至少1个 | 事件列表 |
| milestones | Milestone[] | 是 | [] | - | 里程碑列表 |
| phaseTransitions | PhaseTransition[] | 是 | [] | - | 阶段转换 |
| metadata | TimelineMetadata | 是 | - | - | 元数据 |
| version | number | 是 | 1 | ≥1 | 版本号 |

---

### Milestone

```typescript
interface Milestone {
  id: string;                    // 里程碑ID
  name: string;                  // 里程碑名称
  chapter: number;               // 所在章节
  type: MilestoneType;           // 里程碑类型
  description: string;           // 描述
  achieved: boolean;             // 是否已达成
  achievedAt?: string;           // 达成时间
  createdAt: string;             // 创建时间
}

type MilestoneType = 'realm_breakthrough' | 'plot_twist' | 'climax' | 'resolution';
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 验证规则 | 说明 |
|------|------|------|--------|----------|------|
| id | string | 是 | - | UUID格式 | 里程碑ID |
| name | string | 是 | - | 2-30字符 | 名称 |
| chapter | number | 是 | - | 1-2000 | 所在章节 |
| type | MilestoneType | 是 | - | 枚举值 | 类型 |
| description | string | 是 | - | 10-200字符 | 描述 |
| achieved | boolean | 是 | false | - | 已达成 |
| achievedAt | string | 否 | null | ISO 8601 | 达成时间 |

---

### PhaseTransition

```typescript
interface PhaseTransition {
  id: string;                    // 转换ID
  fromPhase: string;             // 原阶段
  toPhase: string;               // 新阶段
  chapter: number;               // 转换章节
  triggerEvent: string;          // 触发事件ID
  description: string;           // 转换描述
  createdAt: string;             // 创建时间
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 验证规则 | 说明 |
|------|------|------|--------|----------|------|
| id | string | 是 | - | UUID格式 | 转换ID |
| fromPhase | string | 是 | - | 非空 | 原阶段 |
| toPhase | string | 是 | - | 非空 | 新阶段 |
| chapter | number | 是 | - | 1-2000 | 转换章节 |
| triggerEvent | string | 是 | - | 有效事件ID | 触发事件 |
| description | string | 是 | - | 10-200字符 | 转换描述 |

---

## 1.2 辅助数据结构

### TimelineInput

```typescript
interface TimelineInput {
  projectId: string;
  storyCore: StoryCore;
  cultivationSystem: CultivationSystem;
  factions: Faction[];
  totalChapters: number;
}
```

### ValidationResult

```typescript
interface ValidationResult {
  isValid: boolean;
  issues: TimelineIssue[];
  canAutoFix: boolean;
  fixedAt?: string;
}

interface TimelineIssue {
  type: string;
  description: string;
  affectedEvents: string[];
  autoFixable: boolean;
}
```

### TimelineConfig

```typescript
interface TimelineConfig {
  eventsPer100Chapters: number;     // 每100章事件数 (默认15)
  criticalEventRatio: number;       // 关键事件占比 (默认0.2)
  transitionEventInterval: number;  // 过渡事件间隔 (默认30)
  milestoneInterval: number;        // 里程碑间隔 (默认200)
  strictCausalityCheck: boolean;    // 严格因果检查 (默认true)
  maxEventsPer100Chapters: number;  // 最大事件数 (默认25)
  minEventsPer100Chapters: number;  // 最小事件数 (默认5)
  generationModel: string;          // 生成模型 (默认gpt-4o-mini)
  temperature: number;              // 生成温度 (默认0.7)
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    MasterTimeline ||--o{ TimelineEvent : "contains"
    MasterTimeline ||--o{ Milestone : "has"
    MasterTimeline ||--o{ PhaseTransition : "defines"
    TimelineEvent }o--o{ TimelineEvent : "relates"
    TimelineEvent }o--o{ TimelineEvent : "prerequisites"
    Project ||--|| MasterTimeline : "owns"
```

---

## 1.4 数据验证

### 时间轴验证规则

```typescript
// TimelineEvent 验证Schema
const TimelineEventSchema = {
  id: { type: 'string', pattern: '^E-\\d{3}$' },
  type: {
    type: 'string',
    enum: ['breakthrough', 'battle', 'discovery', 'relationship', 'conflict']
  },
  importance: {
    type: 'string',
    enum: ['critical', 'major', 'minor']
  },
  status: {
    type: 'string',
    enum: ['planned', 'occurred', 'adjusted', 'cancelled']
  },
  chapter: { type: 'number', minimum: 1, maximum: 2000 },
  name: { type: 'string', minLength: 2, maxLength: 20 },
  description: { type: 'string', minLength: 10, maxLength: 500 }
};
```

**业务验证规则**：

| 规则 | 描述 | 错误代码 |
|------|------|----------|
| 时间顺序 | 事件章节序需单调递增 | TIMELINE_ORDER_INVALID |
| 因果关系 | 前置事件章节需早于当前事件 | PREREQUISITE_ORDER_INVALID |
| 事件密度 | 每100章事件数需在5-25之间 | EVENT_DENSITY_INVALID |
| 依赖完整性 | 前置事件ID必须存在 | PREREQUISITE_NOT_FOUND |
| 循环依赖 | 不允许事件依赖循环 | CIRCULAR_DEPENDENCY |

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 索引 |
|----------|----------|------|------|
| MasterTimeline | PostgreSQL | JSONB | id, projectId, version |
| TimelineEvent | PostgreSQL | JSONB | id, timelineId, chapter, type |
| Milestone | PostgreSQL | JSONB | id, timelineId, chapter, type |
| PhaseTransition | PostgreSQL | JSONB | id, timelineId, chapter |

### 表结构

```sql
-- 时间轴表
CREATE TABLE timelines (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL,
    events JSONB NOT NULL DEFAULT '[]',
    milestones JSONB NOT NULL DEFAULT '[]',
    phase_transitions JSONB NOT NULL DEFAULT '[]',
    metadata JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_timelines_project ON timelines(project_id);
CREATE INDEX idx_timelines_version ON timelines(version);

-- 事件表（用于快速查询）
CREATE TABLE timeline_events (
    id VARCHAR(20) PRIMARY KEY,
    timeline_id UUID NOT NULL,
    chapter INTEGER NOT NULL,
    type VARCHAR(20) NOT NULL,
    importance VARCHAR(10) NOT NULL,
    status VARCHAR(10) NOT NULL,
    data JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_events_timeline_chapter ON timeline_events(timeline_id, chapter);
CREATE INDEX idx_events_type ON timeline_events(type);
CREATE INDEX idx_events_importance ON timeline_events(importance);
```

---

## 1.6 数据迁移

- 时间轴事件变更需保留历史版本
- 每次更新时 version + 1
- 删除操作需软删除（设置 deletedAt）
- 支持版本回滚

---

## 1.7 示例数据

### 示例时间轴

```json
{
  "id": "tl-001",
  "projectId": "proj-001",
  "events": [
    {
      "id": "E-001",
      "type": "breakthrough",
      "name": "突破练气期",
      "description": "主角在青云宗引气入体，踏入修炼之路",
      "chapter": 50,
      "approximateChapter": 50,
      "location": "青云宗后山",
      "importance": "critical",
      "impact": ["protagonist"],
      "relatedEvents": [],
      "prerequisites": [],
      "status": "planned",
      "createdAt": "2024-01-01T00:00:00Z",
      "updatedAt": "2024-01-01T00:00:00Z"
    },
    {
      "id": "E-002",
      "type": "battle",
      "name": "宗门大比",
      "description": "主角参加青云宗年度大比，获得外门第一",
      "chapter": 120,
      "approximateChapter": 120,
      "location": "青云宗演武场",
      "importance": "major",
      "impact": ["protagonist", "faction-qingyun"],
      "relatedEvents": ["E-001"],
      "prerequisites": ["E-001"],
      "status": "planned",
      "createdAt": "2024-01-01T00:00:00Z",
      "updatedAt": "2024-01-01T00:00:00Z"
    }
  ],
  "milestones": [
    {
      "id": "M-001",
      "name": "踏入仙途",
      "chapter": 50,
      "type": "realm_breakthrough",
      "description": "主角突破练气期，正式踏入修仙之路",
      "achieved": false,
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ],
  "phaseTransitions": [
    {
      "id": "PT-001",
      "fromPhase": "凡人",
      "toPhase": "练气期",
      "chapter": 50,
      "triggerEvent": "E-001",
      "description": "主角突破至练气期",
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ],
  "metadata": {
    "totalEvents": 300,
    "chapterRange": [1, 2000],
    "estimatedChapters": 2000,
    "generatedAt": "2024-01-01T00:00:00Z"
  },
  "version": 1,
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-01T00:00:00Z"
}
```
