# M02 - 故事母题与冲突引擎 - 数据模型

## 1.1 核心数据结构

### StoryCore（故事核心）

```typescript
interface StoryCore {
  // 基础信息
  id: string;                           // 核心ID，格式：sc-{uuid}
  projectId: string;                    // 项目ID

  // 核心主题
  themeSet: ThemeSet;                   // 主题集合

  // 冲突结构
  conflictStructure: ConflictStructure; // 冲突结构

  // 角色弧光
  protagonistArc: CharacterArc;         // 主角成长弧光

  // 最终Boss
  finalBoss: BossDefinition;            // 最终Boss定义

  // 推进阶段
  progressionStages: ProgressionStage[]; // 推进阶段列表

  // 验证报告
  validation: ValidationReport;         // 主题验证报告

  // 版本控制
  version: number;                      // 版本号

  // 时间戳
  createdAt: string;                    // 创建时间
  updatedAt: string;                    // 更新时间
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：sc-{uuid} |
| projectId | string | 是 | 关联项目ID |
| themeSet | ThemeSet | 是 | 核心主题集合 |
| conflictStructure | ConflictStructure | 是 | 多层次冲突结构 |
| protagonistArc | CharacterArc | 是 | 主角三阶段成长弧光 |
| finalBoss | BossDefinition | 是 | 最终Boss定义 |
| progressionStages | ProgressionStage[] | 是 | 5-7个推进阶段 |
| validation | ValidationReport | 是 | 验证报告 |
| version | number | 是 | 初始为1，每次修改递增 |
| createdAt | string | 是 | ISO 8601格式 |
| updatedAt | string | 是 | ISO 8601格式 |

---

### ThemeSet（主题集合）

```typescript
interface ThemeSet {
  // 主主题
  primary: Theme;                       // 主要主题

  // 次要主题
  secondary?: Theme[];                  // 次要主题（可选）

  // 主题关系
  relationships?: ThemeRelationship[];  // 主题间关系

  // 一致性评分
  consistency: ThemeConsistency;        // 主题一致性
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| primary | Theme | 是 | 主要主题，唯一 |
| secondary | Theme[] | 否 | 0-2个次要主题 |
| relationships | ThemeRelationship[] | 否 | 主题间关系描述 |
| consistency | ThemeConsistency | 是 | 一致性评分0-1 |

---

### Theme（主题）

```typescript
interface Theme {
  // 基础信息
  id: string;                           // 主题ID，格式：t-{uuid}
  name: string;                         // 主题名称

  // 主题描述
  description: string;                  // 详细描述（100-200字）
  keywords: string[];                   // 关键词（3-5个）

  // 价值陈述
  valueStatement: string;               // 价值陈述（一句话）
  philosophicalQuestion: string;        // 哲学问题

  // 体现方式
  manifestation: {
    character: string;                  // 角色层面体现
    plot: string;                       // 情节层面体现
    world: string;                      // 世界层面体现
  };

  // 对立面
  opposite: string;                     // 对立主题

  // 元数据
  metadata: ThemeMetadata;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：t-{uuid} |
| name | string | 是 | 如："逆天改命" |
| description | string | 是 | 100-200字描述 |
| keywords | string[] | 是 | 3-5个关键词 |
| valueStatement | string | 是 | 一句话概括价值观 |
| philosophicalQuestion | string | 是 | 引发思考的哲学问题 |
| manifestation | object | 是 | 三层面体现方式 |
| opposite | string | 是 | 对立主题名称 |

---

### ThemeMetadata（主题元数据）

```typescript
interface ThemeMetadata {
  // 主题类型
  type: 'existence' | 'knowledge' | 'power' | 'belonging' | 'identity';

  // 适用类型
  applicableGenres: string[];           // 适用小说类型

  // 经典案例
  classicExamples: string[];            // 经典作品案例

  // 使用频率
  popularity: number;                   // 0-1，越接近1越常见
}
```

---

### ConflictStructure（冲突结构）

```typescript
interface ConflictStructure {
  // 外部冲突
  external: ExternalConflict;           // 外部冲突定义

  // 内部冲突
  internal: InternalConflict;           // 内部冲突定义

  // 冲突关系
  relationship: ConflictRelationship;   // 内外冲突关系

  // 冲突升级
  escalation: ConflictEscalation[];     // 冲突升级路径
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| external | ExternalConflict | 是 | 外部冲突（人/环境/命运）|
| internal | InternalConflict | 是 | 内部冲突（信念/欲望/身份）|
| relationship | ConflictRelationship | 是 | 内外冲突关联 |
| escalation | ConflictEscalation[] | 是 | 3-5个升级阶段 |

---

### ExternalConflict（外部冲突）

```typescript
interface ExternalConflict {
  // 冲突类型
  type: 'character' | 'organization' | 'world' | 'fate';

  // 对立者
  antagonist: {
    id: string;                         // 对立者ID
    name: string;                       // 名称
    type: string;                       // 类型
    motivation: string;                 // 对立动机
  };

  // 冲突来源
  source: string;                       // 冲突来源描述

  // 具体冲突点
  conflictPoints: string[];             // 3-5个具体冲突点

  // 冲突强度
  intensity: {
    initial: number;                    // 初始强度 0-1
    peak: number;                       // 峰值强度 0-1
  };
}
```

---

### InternalConflict（内部冲突）

```typescript
interface InternalConflict {
  // 冲突类型
  type: 'belief' | 'desire' | 'identity';

  // 冲突描述
  description: string;                  // 内部冲突描述

  // 对立要素
  opposingElements: {
    a: string;                          // 要素A（如：复仇）
    b: string;                          // 要素B（如：宽恕）
  };

  // 关键抉择点
  keyChoices: Array<{
    chapter: number;
    choice: string;
    consequence: string;
  }>;

  // 解决方向
  resolution: {
    direction: string;                  // 解决方向
    sacrifice: string;                  // 需要牺牲什么
  };
}
```

---

### CharacterArc（角色弧光）

```typescript
interface CharacterArc {
  // 起始状态
  startState: CharacterState;           // 起始状态

  // 目标状态
  goalState: CharacterState;            // 目标状态

  // 三阶段成长
  phases: {
    awakening: ArcPhase;                // 觉醒阶段
    conflict: ArcPhase;                 // 冲突阶段
    transcendence: ArcPhase;            // 超越阶段
  };

  // 成长指标
  metrics: GrowthMetrics;               // 成长指标

  // 关键转折点
  turningPoints: TurningPoint[];        // 关键转折点
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| startState | CharacterState | 是 | 起始状态 |
| goalState | CharacterState | 是 | 目标状态 |
| phases | object | 是 | 三阶段成长 |
| metrics | GrowthMetrics | 是 | 成长轨迹 |
| turningPoints | TurningPoint[] | 是 | 3-5个转折点 |

---

### CharacterState（角色状态）

```typescript
interface CharacterState {
  // 力量状态
  power: {
    level: string;                      // 力量等级
    capabilities: string[];             // 能力列表
  };

  // 心理状态
  mindset: {
    belief: string;                     // 核心信念
    flaw: string;                       // 致命弱点
    motivation: string;                 // 核心动机
  };

  // 社会状态
  social: {
    status: string;                     // 社会地位
    relationships: string[];            // 关系网
  };
}
```

---

### ArcPhase（弧光阶段）

```typescript
interface ArcPhase {
  // 章节范围
  chapterRange: [number, number];

  // 阶段目标
  objective: string;

  // 触发事件
  triggerEvent: string;

  // 内心变化
  internalChange: string;

  // 关键里程碑
  milestone: string;

  // 阶段测试
  test: {
    challenge: string;                  // 挑战
    failure: string;                    // 可能的失败
    success: string;                    // 成功条件
  };
}
```

---

### GrowthMetrics（成长指标）

```typescript
interface GrowthMetrics {
  // 力量成长
  power: {
    start: string;
    end: string;
    milestones: Array<{
      chapter: number;
      level: string;
      event: string;
    }>;
  };

  // 情感成长
  emotional: {
    start: string;                      // 起始情感状态
    end: string;                        // 目标情感状态
    keyChanges: string[];               // 关键变化点
  };

  // 哲学成长
  philosophical: {
    initialUnderstanding: string;       // 初始理解
    finalUnderstanding: string;         // 最终理解
    revelation: string;                 // 顿悟时刻
  };
}
```

---

### BossDefinition（Boss定义）

```typescript
interface BossDefinition {
  // 基本信息
  id: string;                           // Boss ID，格式：boss-{uuid}
  name: string;                         // 名字
  title: string;                        // 头衔/称号

  // 与主角的对立关系
  opposition: BossOpposition;           // 对立关系

  // 力量设计
  power: BossPower;                     // 力量设计

  // 动机与背景
  motivation: BossMotivation;           // 动机背景

  // 对抗史
  encounters: BossEncounters;           // 对抗历史

  // 角色深度
  depth: BossDepth;                     // 角色深度
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：boss-{uuid} |
| name | string | 是 | 名字 |
| title | string | 是 | 称号 |
| opposition | BossOpposition | 是 | 与主角的对立 |
| power | BossPower | 是 | 力量设计 |
| motivation | BossMotivation | 是 | 动机背景 |
| encounters | BossEncounters | 是 | 对抗历史 |
| depth | BossDepth | 是 | 角色深度 |

---

### BossOpposition（Boss对立关系）

```typescript
interface BossOpposition {
  // 对立主题
  theme: string;                        // 对立的主题

  // 对立类型
  type: 'mirror' | 'nemesis' | 'system' | 'transcendent';

  // 镜像关系
  mirror: {
    isMirror: boolean;                  // 是否是主角的"镜像"
    foilAspects: string[];              // 对比哪些方面
  };

  // 理念对立
  philosophicalOpposition: {
    protagonistBelief: string;          // 主角信念
    antagonistBelief: string;           // 反派信念
    conflictPoint: string;              // 冲突点
  };
}
```

---

### BossPower（Boss力量）

```typescript
interface BossPower {
  // 力量等级
  startingLevel: string;                // 初始力量
  finalLevel: string;                   // 最终力量

  // 成长方式
  growthMethod: string;                 // 与主角不同的成长方式

  // 特殊能力
  specialAbilities: {
    unique: string[];                   // 独特能力
    counterToProtagonist: string[];     // 克制主角的能力
  };

  // 力量来源
  source: string;                       // 力量来源
}
```

---

### BossEncounters（Boss对抗史）

```typescript
interface BossEncounters {
  // 初次相遇
  firstEncounter: {
    chapter: number;
    outcome: string;
    impression: string;
  };

  // 中期对抗
  middleEncounters: Array<{
    chapter: number;
    context: string;
    outcome: string;
    powerGap: string;                   // 力量差距描述
  }>;

  // 最终对决
  finalEncounter: {
    chapter: number;
    setup: string;                      // 铺垫
    battle: string;                     // 战斗特点
    resolution: string;                 // 解决方式
  };
}
```

---

### ProgressionStage（推进阶段）

```typescript
interface ProgressionStage {
  // 基础信息
  id: string;                           // 阶段ID，格式：ps-{uuid}
  stageNumber: number;                  // 阶段序号
  name: string;                         // 阶段名称

  // 章节范围
  chapterRange: [number, number];

  // 核心目标
  objective: string;

  // 障碍设计
  obstacles: {
    primary: string;                    // 主要障碍
    secondary: string[];                // 次要障碍
  };

  // 成长收获
  growth: {
    power: string;                      // 力量提升
    relationship: string;               // 人脉变化
    knowledge: string;                  // 认知提升
  };

  // 主题体现
  theme: {
    aspect: string;                     // 体现主题的方面
    lesson: string;                     // 学到的教训
  };

  // 过渡
  transition: {
    trigger: string;                    // 触发事件
    nextStage: string;                  // 下一阶段ID
  };
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：ps-{uuid} |
| stageNumber | number | 是 | 从1开始连续 |
| name | string | 是 | 如："初入江湖" |
| chapterRange | [number, number] | 是 | 章节范围 |
| objective | string | 是 | 核心目标 |
| obstacles | object | 是 | 障碍设计 |
| growth | object | 是 | 成长收获 |
| theme | object | 是 | 主题体现 |

---

### ValidationReport（验证报告）

```typescript
interface ValidationReport {
  // 整体评分
  overallScore: number;                 // 0-1

  // 各维度评分
  dimensions: {
    themeClarity: number;               // 主题清晰度 0-1
    conflictDepth: number;              // 冲突深度 0-1
    arcConsistency: number;             // 弧光一致性 0-1
    bossRelevance: number;              // Boss相关性 0-1
    pacing: number;                     // 节奏合理性 0-1
  };

  // 问题列表
  issues: ValidationIssue[];

  // 优势总结
  strengths: string[];

  // 整体建议
  recommendations: string[];
}
```

---

## 1.2 辅助数据结构

### ThemeRelationship（主题关系）

```typescript
interface ThemeRelationship {
  themeA: string;                       // 主题A的ID
  themeB: string;                       // 主题B的ID
  type: 'complementary' | 'contradictory' | 'hierarchical';
  description: string;                  // 关系描述
}
```

---

### ConflictRelationship（冲突关系）

```typescript
interface ConflictRelationship {
  // 关联方式
  type: 'trigger' | 'mirror' | 'complicate';

  // 描述
  externalToInternal: string;           // 外部如何触发内部
  interaction: string;                  // 内外交互方式
  resolution: string;                   // 如何统一解决
}
```

---

### TurningPoint（转折点）

```typescript
interface TurningPoint {
  chapter: number;                      // 章节号
  event: string;                        // 事件描述
  impact: string;                       // 影响描述
  before: string;                       // 转折前状态
  after: string;                        // 转折后状态
}
```

---

### ConflictEscalation（冲突升级）

```typescript
interface ConflictEscalation {
  level: number;                        // 升级等级 1-5
  chapter: number;                      // 发生章节
  trigger: string;                      // 触发事件
  escalation: string;                   // 升级方式
  stakes: string;                       // 赌注提高
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    StoryCore ||--|| ThemeSet : "contains"
    StoryCore ||--|| ConflictStructure : "contains"
    StoryCore ||--|| CharacterArc : "contains"
    StoryCore ||--|| BossDefinition : "contains"
    StoryCore ||--o{ ProgressionStage : "has"
    StoryCore ||--|| ValidationReport : "validated_by"

    ThemeSet ||--|| Theme : "primary"
    ThemeSet ||--o{ Theme : "secondary"
    ThemeSet ||--o{ ThemeRelationship : "has"

    ConflictStructure ||--|| ExternalConflict : "has"
    ConflictStructure ||--|| InternalConflict : "has"
    ConflictStructure ||--o{ ConflictEscalation : "escalates"

    CharacterArc ||--|| CharacterState : "starts_as"
    CharacterArc ||--|| CharacterState : "ends_as"
    CharacterArc ||--o{ TurningPoint : "has"

    BossDefinition ||--|| BossOpposition : "defines"
    BossDefinition ||--|| BossPower : "has"
    BossDefinition ||--|| BossEncounters : "records"
```

**关系说明**：

1. **StoryCore → ThemeSet**：1对1，一个故事核心包含一个主题集合
2. **ThemeSet → Theme**：1对多（1-3个），一个主题集合包含主主题和可选的次要主题
3. **ConflictStructure → External/Internal**：1对1，包含内外冲突各一个
4. **CharacterArc → CharacterState**：1对2，包含起始和目标状态
5. **StoryCore → ProgressionStage**：1对多（5-7个），包含多个推进阶段

---

## 1.4 数据验证

### 主题集合验证

```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional

class Theme(BaseModel):
    id: str = Field(..., regex=r'^t-[a-f0-9-]+$')
    name: str = Field(..., min_length=2, max_length=20)
    description: str = Field(..., min_length=100, max_length=500)
    keywords: List[str] = Field(..., min_items=3, max_items=5)
    valueStatement: str = Field(..., min_length=10, max_length=100)
    philosophicalQuestion: str = Field(..., min_length=10, max_length=200)

class ThemeSet(BaseModel):
    primary: Theme
    secondary: Optional[List[Theme]] = None
    consistency: ThemeConsistency

    @validator('secondary')
    def validate_secondary(cls, v):
        # 规则1: 最多2个次要主题
        if v is not None and len(v) > 2:
            raise ValueError('最多只能有2个次要主题')

        # 规则2: 次要主题不能与主主题相同
        if v is not None:
            primary_name = None  # 需要从上下文获取
            for theme in v:
                if theme.name == primary_name:
                    raise ValueError('次要主题不能与主主题相同')

        return v

    @validator('consistency')
    def validate_consistency(cls, v, values):
        # 规则3: 一致性评分必须在合理范围
        if v.score < 0.5:
            raise ValueError('主题一致性过低，需要重新设计')
        return v
```

---

### 冲突结构验证

```python
class ConflictStructure(BaseModel):
    external: ExternalConflict
    internal: InternalConflict
    relationship: ConflictRelationship
    escalation: List[ConflictEscalation] = Field(..., min_items=3, max_items=5)

    @validator('escalation')
    def validate_escalation(cls, v):
        # 规则1: 升级等级必须连续
        levels = [e.level for e in v]
        if levels != sorted(set(levels)):
            raise ValueError('升级等级必须连续且唯一')

        # 规则2: 章节号必须递增
        chapters = [e.chapter for e in v]
        if chapters != sorted(chapters):
            raise ValueError('升级阶段章节号必须递增')

        return v
```

---

### 角色弧光验证

```python
class CharacterArc(BaseModel):
    startState: CharacterState
    goalState: CharacterState
    phases: ArcPhases
    metrics: GrowthMetrics
    turningPoints: List[TurningPoint] = Field(..., min_items=3, max_items=5)

    @validator('turningPoints')
    def validate_turning_points(cls, v):
        # 规则1: 章节号必须递增
        chapters = [t.chapter for t in v]
        if chapters != sorted(chapters):
            raise ValueError('转折点章节号必须递增')

        # 规则2: 必须有明确的变化
        for tp in v:
            if tp.before == tp.after:
                raise ValueError(f'转折点在{tp.chapter}章没有实际变化')

        return v
```

---

### Boss定义验证

```python
class BossDefinition(BaseModel):
    id: str = Field(..., regex=r'^boss-[a-f0-9-]+$')
    name: str = Field(..., min_length=2, max_length=30)
    title: str = Field(..., min_length=2, max_length=50)
    opposition: BossOpposition
    power: BossPower
    motivation: BossMotivation
    encounters: BossEncounters
    depth: BossDepth

    @validator('opposition')
    def validate_opposition(cls, v):
        # 规则1: 必须有明确的对立主题
        if not v.theme or not v.philosophicalOpposition:
            raise ValueError('Boss必须有与主角对立的主题或哲学')

        return v
```

---

## 1.5 数据持久化

### PostgreSQL 存储结构

```sql
-- 故事核心表
CREATE TABLE story_cores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    theme_set JSONB NOT NULL,
    conflict_structure JSONB NOT NULL,
    protagonist_arc JSONB NOT NULL,
    final_boss JSONB NOT NULL,
    progression_stages JSONB NOT NULL,
    validation JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 主题库（模板）
CREATE TABLE theme_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT NOT NULL,
    keywords TEXT[] NOT NULL,
    value_statement TEXT NOT NULL,
    philosophical_question TEXT NOT NULL,
    opposite VARCHAR(50),
    type VARCHAR(20) NOT NULL,
    applicable_genres TEXT[] NOT NULL,
    popularity FLOAT DEFAULT 0.5,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_story_cores_project ON story_cores(project_id);
CREATE INDEX idx_story_cores_updated ON story_cores(updated_at DESC);
CREATE INDEX idx_theme_templates_type ON theme_templates(type);
CREATE INDEX idx_theme_templates_popularity ON theme_templates(popularity DESC);
```

---

### JSONB 结构示例

```json
{
  "id": "sc-001",
  "projectId": "proj-001",
  "themeSet": {
    "primary": {
      "id": "t-001",
      "name": "逆天改命",
      "description": "主角不甘接受命运的安排，通过自身努力和机缘，最终打破天地束缚，成就无上大道...",
      "keywords": ["打破命运", "反抗", "抗争", "自强", "逆天"],
      "valueStatement": "我命由我不由天",
      "philosophicalQuestion": "命运是否可以被改变？",
      "manifestation": {
        "character": "主角性格坚韧不屈，面对强权不低头",
        "plot": "多次面临必死之境却凭借意志逆转",
        "world": "世界存在天命束缚，主角最终打破"
      },
      "opposite": "顺应天命"
    },
    "secondary": [
      {
        "id": "t-002",
        "name": "守护所爱",
        "description": "主角在成长路上始终不忘守护身边的人...",
        "keywords": ["守护", "牺牲", "羁绊", "情义"],
        "valueStatement": "所爱之人，不惜一切守护",
        "philosophicalQuestion": "力量是为了什么？",
        "manifestation": {
          "character": "主角重情重义",
          "plot": "多次为救同伴涉险",
          "world": "在残酷修仙界中保持温情"
        },
        "opposite": "唯利是图"
      }
    ],
    "consistency": {
      "score": 0.92,
      "issues": []
    }
  },
  "conflictStructure": {
    "external": {
      "type": "fate",
      "antagonist": {
        "id": "ant-001",
        "name": "天道",
        "type": "超然存在",
        "motivation": "维持世界秩序，压制异类"
      },
      "source": "主角觉醒的特殊体质被天道视为威胁",
      "conflictPoints": [
        "天劫频繁降临",
        "各大势力受天命暗示追杀",
        "世界法则压制主角修为"
      ],
      "intensity": {
        "initial": 0.3,
        "peak": 1.0
      }
    },
    "internal": {
      "type": "belief",
      "description": "主角在"顺应天命保全性命"和"逆天改命守护所爱"之间挣扎",
      "opposingElements": {
        "a": "顺应天命，妥协保命",
        "b": "逆天改命，哪怕身死"
      },
      "keyChoices": [
        {
          "chapter": 180,
          "choice": "是否为了突破而伤害无辜",
          "consequence": "选择不伤害，导致突破失败"
        }
      ],
      "resolution": {
        "direction": "最终选择逆天而行，但不损无辜",
        "sacrifice": "放弃了更快的捷径"
      }
    },
    "relationship": {
      "type": "mirror",
      "externalToInternal": "天道的压力迫使主角做出抉择",
      "interaction": "外部压力越大，内心挣扎越激烈",
      "resolution": "通过外部斗争解决内心困惑"
    },
    "escalation": [
      {
        "level": 1,
        "chapter": 50,
        "trigger": "第一次天劫",
        "escalation": "从被动躲避转为主动寻找原因",
        "stakes": "只是个人安危"
      },
      {
        "level": 3,
        "chapter": 800,
        "trigger": "天道直接出手",
        "escalation": "从应对天劫转为对抗天道化身",
        "stakes": "关系到身边所有人的性命"
      }
    ]
  },
  "protagonistArc": {
    "startState": {
      "power": {
        "level": "凡人",
        "capabilities": ["毅力坚韧", "武艺基础"]
      },
      "mindset": {
        "belief": "想要保护妹妹",
        "flaw": "过于执着，不懂变通",
        "motivation": "守护亲人"
      },
      "social": {
        "status": "山村少年",
        "relationships": ["妹妹"]
      }
    },
    "goalState": {
      "power": {
        "level": "超越天道",
        "capabilities": ["改写法则", "创造世界"]
      },
      "mindset": {
        "belief": "守护所爱，但不限于亲人",
        "flaw": "无明显弱点（或仍有的放不下）",
        "motivation": "创造新秩序"
      },
      "social": {
        "status": "至高存在",
        "relationships": ["众生"]
      }
    },
    "phases": {
      "awakening": {
        "chapterRange": [1, 400],
        "objective": "认清现实，确立目标",
        "triggerEvent": "妹妹被抓走",
        "internalChange": "从单纯少年认识到修仙界残酷",
        "milestone": "筑基成功，踏入修仙界"
      },
      "conflict": {
        "chapterRange": [401, 1600],
        "objective": "在压迫中成长",
        "triggerEvent": "首次面临必死抉择",
        "internalChange": "在守护和变通间寻找平衡",
        "milestone": "渡过多次生死劫"
      },
      "transcendence": {
        "chapterRange": [1601, 2000],
        "objective": "超越天道",
        "triggerEvent": "最终决战",
        "internalChange": "从个人守护上升到守护众生",
        "milestone": "破碎虚空，创造新世界"
      }
    },
    "metrics": {
      "power": {
        "start": "凡人",
        "end": "超越天道",
        "milestones": [
          {"chapter": 50, "level": "练气期", "event": "进入宗门"},
          {"chapter": 200, "level": "筑基期", "event": "秘境试炼"},
          {"chapter": 600, "level": "金丹期", "event": "宗门大战"},
          {"chapter": 1200, "level": "元婴期", "event": "渡劫"},
          {"chapter": 1800, "level": "化神期", "event": "对抗天道化身"}
        ]
      }
    },
    "turningPoints": [
      {
        "chapter": 180,
        "event": "第一次杀人",
        "impact": "从不愿伤人到学会狠辣",
        "before": "不愿伤害任何人",
        "after": "明白修仙界残酷，该出手时绝不手软"
      },
      {
        "chapter": 800,
        "event": "为了突破伤害无辜",
        "impact": "深刻反思，确立底线",
        "before": "认为力量最重要",
        "after": "明白力量也要有底线"
      }
    ]
  },
  "finalBoss": {
    "id": "boss-001",
    "name": "天道化身",
    "title": "昊天上帝",
    "opposition": {
      "theme": "顺应天命",
      "type": "system",
      "mirror": {
        "isMirror": false,
        "foilAspects": ["代表秩序vs自由", "冷漠vs有情"]
      },
      "philosophicalOpposition": {
        "protagonistBelief": "我命由我不由天",
        "antagonistBelief": "众生皆在天道掌控之中",
        "conflictPoint": "命运的自主权"
      }
    },
    "power": {
      "startingLevel": "远超主角",
      "finalLevel": "与主角相当",
      "growthMethod": "不需要成长，始终强大",
      "specialAbilities": {
        "unique": ["操控天劫", "改写法则"],
        "counterToProtagonist": ["压制主角的特殊体质"]
      },
      "source": "天地意志的凝聚"
    },
    "motivation": {
      "primary": "维护世界秩序，消除变数",
      "philosophy": "秩序高于自由，牺牲少数保全多数",
      "backstory": "在远古时代曾面临世界崩坏，因此不惜一切维护秩序"
    },
    "encounters": {
      "firstEncounter": {
        "chapter": 350,
        "outcome": "主角被碾压，勉强逃脱",
        "impression": "不可战胜的恐怖存在"
      },
      "middleEncounters": [
        {
          "chapter": 900,
          "context": "主角成长后再次相遇",
          "outcome": "仍不敌，但能自保",
          "powerGap": "差距仍大，但可见缩小"
        },
        {
          "chapter": 1500,
          "context": "主角渡过天劫",
          "outcome": "击退化身，但未伤根本",
          "powerGap": "差距进一步缩小"
        }
      ],
      "finalEncounter": {
        "chapter": 1950,
        "setup": "主角集结所有力量，天道化身也展现真正实力",
        "battle": "天地变色，法则崩坏，最终主角以打破旧的秩序创造新的秩序获胜",
        "resolution": "主角理解天道的苦衷，但选择创造更好的世界"
      }
    },
    "depth": {
      "sympathetic": true,
      "complexity": 0.8,
      "redemption": false
    }
  },
  "progressionStages": [
    {
      "id": "ps-001",
      "stageNumber": 1,
      "name": "初入仙途",
      "chapterRange": [1, 300],
      "objective": "从凡人踏入修仙界",
      "obstacles": {
        "primary": "资质平平，无法入门",
        "secondary": ["宗门选拔失败", "遭受嘲笑"]
      },
      "growth": {
        "power": "练气期圆满",
        "relationship": "结识师兄弟，建立初步人脉",
        "knowledge": "了解修仙界基本规则"
      },
      "theme": {
        "aspect": "逆境中的坚持",
        "lesson": "成功需要毅力和机缘"
      },
      "transition": {
        "trigger": "筑基成功，成为正式修士",
        "nextStage": "ps-002"
      }
    }
  ],
  "validation": {
    "overallScore": 0.88,
    "dimensions": {
      "themeClarity": 0.92,
      "conflictDepth": 0.90,
      "arcConsistency": 0.85,
      "bossRelevance": 0.95,
      "pacing": 0.82
    },
    "issues": [],
    "strengths": [
      "主题鲜明，"逆天改命"与"守护所爱"相互支撑",
      "冲突层次丰富，内外交织",
      "Boss设计有深度，非单纯反派"
    ],
    "recommendations": [
      "建议在中期增加主角对"力量与底线"的更多思考",
      "可以考虑增加一个与主角镜像对比的角色"
    ]
  },
  "version": 1,
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-01T00:00:00Z"
}
```

---

## 1.6 数据转换

### 从项目定位到主题

```python
def positioning_to_theme(
    positioning: ProjectPositioning,
    user_preferences: Optional[ThemePreferences] = None
) -> ThemeSet:
    """将项目定位转换为主题集合"""

    # 1. 分析定位确定主题类型
    theme_type = analyze_genre_theme_type(positioning.genre)

    # 2. 从主题库筛选匹配主题
    candidate_themes = query_themes_by_type(theme_type)

    # 3. 根据用户偏好选择或生成主题
    if user_preferences and user_preferences.central_theme:
        primary_theme = customize_theme(
            user_preferences.central_theme,
            positioning
        )
    else:
        primary_theme = select_best_theme(candidate_themes, positioning)

    # 4. 选择次要主题
    secondary_themes = select_complementary_themes(
        primary_theme,
        candidate_themes
    )

    # 5. 验证一致性
    consistency = validate_theme_consistency(
        primary_theme,
        secondary_themes
    )

    return ThemeSet(
        primary=primary_theme,
        secondary=secondary_themes,
        consistency=consistency
    )
```

---

## 1.7 数据迁移

### 版本升级

```sql
-- v1 -> v2 迁移脚本
-- 添加 philosophical_question 字段
ALTER TABLE story_cores
ALTER COLUMN theme_set
SET DATA TYPE jsonb
USING jsonb_set(
    theme_set,
    '{primary,philosophicalQuestion}',
    COALESCE(theme_set->'primary'->>'philosophicalQuestion', '什么是真正的人生意义？')
);

-- 更新主题模板表
ALTER TABLE theme_templates
ADD COLUMN IF NOT EXISTS opposite VARCHAR(50);

UPDATE theme_templates
SET opposite = CASE name
    WHEN '逆天改命' THEN '顺应天命'
    WHEN '守护所爱' THEN '唯利是图'
    ELSE '未知'
END;
```
