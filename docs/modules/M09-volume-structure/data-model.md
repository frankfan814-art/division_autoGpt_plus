# M09 - 分卷结构规划器 - 数据模型

## 1.1 核心数据结构

### VolumePlan（分卷计划）

```typescript
interface VolumePlan {
  // 基础信息
  id: string;                           // 计划ID
  projectId: string;                    // 项目ID

  // 分卷列表
  volumes: Volume[];                    // 分卷列表

  // 过渡钩子
  transitions: VolumeTransition[];      // 分卷间过渡

  // 元数据
  metadata: VolumePlanMetadata;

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
| id | string | 是 | 格式：vp-{uuid} |
| projectId | string | 是 | 关联项目ID |
| volumes | Volume[] | 是 | 分卷列表，按卷号排序 |
| transitions | VolumeTransition[] | 是 | 过渡列表，数量=volumes-1 |
| metadata | VolumePlanMetadata | 是 | 计划元数据 |
| version | number | 是 | 初始为1，每次修改递增 |
| createdAt | string | 是 | ISO 8601格式 |
| updatedAt | string | 是 | ISO 8601格式 |

---

### Volume（分卷）

```typescript
interface Volume {
  // 基础信息
  id: string;                           // 分卷ID
  volumeNumber: number;                 // 卷号（从1开始）
  name: string;                         // 卷名

  // 章节范围
  chapterRange: [number, number];       // [起始章节, 结束章节]
  chapterCount: number;                 // 章节数

  // 内容设计
  theme: string;                        // 主题（如："初入仙途"）
  mainConflict: string;                 // 主要冲突

  // 高潮与结局
  climaxEvent: string;                  // 高潮事件ID（引用时间轴事件）
  resolutionEvent: string;              // 结局事件ID

  // 节奏分配
  pacing: VolumePacing;                 // 起承转合章节分配

  // 角色弧线
  characterArcs: CharacterArc[];        // 主要角色的成长弧线

  // 时间戳
  createdAt: string;
  updatedAt: string;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：vol-{uuid} |
| volumeNumber | number | 是 | 从1开始，连续递增 |
| name | string | 是 | 如："崛起篇·初入仙途" |
| chapterRange | [number, number] | 是 | 闭区间，如：[1, 180] |
| chapterCount | number | 是 | = chapterRange[1] - chapterRange[0] + 1 |
| theme | string | 是 | 简短主题描述 |
| mainConflict | string | 是 | 本卷主要冲突 |
| climaxEvent | string | 是 | 时间轴事件ID |
| resolutionEvent | string | 否 | 时间轴事件ID |
| pacing | VolumePacing | 是 | 节奏分配 |
| characterArcs | CharacterArc[] | 是 | 至少包含主角 |

**验证规则**：

```python
def validate_volume(volume: Volume) -> list[str]:
    errors = []

    # 规则1: 章节数合理范围
    if volume.chapterCount < 50:
        errors.append("章节数少于50")
    if volume.chapterCount > 300:
        errors.append("章节数超过300")

    # 规则2: 高潮在分卷范围内
    climax_chapter = get_event_chapter(volume.climaxEvent)
    if not (volume.chapterRange[0] <= climax_chapter <= volume.chapterRange[1]):
        errors.append("高潮事件不在分卷范围内")

    # 规则3: 高潮在后20%位置
    climax_position = (climax_chapter - volume.chapterRange[0]) / volume.chapterCount
    if climax_position < 0.8:
        errors.append(f"高潮位置偏前（{climax_position:.2%}，应≥80%）")

    # 规则4: 节奏分配总和等于章节数
    pacing_sum = sum(volume.pacing.__dict__.values())
    if pacing_sum != volume.chapterCount:
        errors.append(f"节奏分配不匹配（{pacing_sum} vs {volume.chapterCount}）")

    return errors
```

---

### VolumePacing（节奏分配）

```typescript
interface VolumePacing {
  opening: number;      // 开篇（铺垫）章节数
  development: number;  // 发展（上升）章节数
  climax: number;       // 高潮章节数
  resolution: number;   // 结局（回落）章节数
}
```

**默认比例**：20% : 50% : 20% : 10%

**示例**（180章）：
```typescript
{
  opening: 36,      // 20% - 开篇引入
  development: 90,  // 50% - 冲突发展
  climax: 36,       // 20% - 高潮对决
  resolution: 18    // 10% - 结局收尾
}
```

---

### CharacterArc（角色弧线）

```typescript
interface CharacterArc {
  characterId: string;       // 角色ID
  characterName: string;     // 角色名称
  startState: string;        // 起始状态
  endState: string;          // 结束状态
  arcType: 'growth' | 'decline' | 'flat';  // 弧线类型
  keyMoments: string[];      // 关键时刻事件ID列表
}
```

**弧线类型**：

| 类型 | 说明 | 示例 |
|------|------|------|
| growth | 成长型 | 从凡人到金丹期 |
| decline | 衰落型 | 从天才到废人 |
| flat | 平稳型 | 保持现状 |

---

### VolumeTransition（分卷过渡）

```typescript
interface VolumeTransition {
  id: string;                           // 过渡ID
  fromVolume: string;                   // 源分卷（卷号）
  toVolume: string;                     // 目标分卷（卷号）
  chapter: number;                      // 过渡章节号

  // 过渡内容
  type: TransitionType;                 // 过渡类型
  description: string;                  // 过渡描述（2-3句话）
  hook: string;                         // 钩子（一句话，引发悬念）

  // 时间戳
  createdAt: string;
}
```

**TransitionType**：

```typescript
type TransitionType =
  | 'cliffhanger'   // 悬念型：在关键时刻中断
  | 'summary'       // 总结型：总结本卷内容
  | 'teaser'        // 预告型：预告下卷内容
  | 'timejump';     // 时间跳跃：时间流逝
```

**示例**：

```typescript
// 悬念型
{
  type: 'cliffhanger',
  description: '就在林凡即将突破筑基的关键时刻，一道恐怖的气息突然降临，整个青云宗都在颤抖...',
  hook: '就在突破的关键时刻...'
}

// 时间跳跃型
{
  type: 'timejump',
  description: '三年后，林凡已是筑基期修士，离开了青云宗，踏上了更广阔的修仙之路。',
  hook: '三年后...'
}
```

---

### VolumePlanMetadata（分卷计划元数据）

```typescript
interface VolumePlanMetadata {
  totalVolumes: number;                 // 总分卷数
  totalChapters: number;                // 总章节数
  avgChaptersPerVolume: number;         // 平均每卷章节数
  balanceScore: number;                 // 平衡度评分（0-1）

  // 统计信息
  chapterRange: [number, number];       // 章节范围
  minChapterCount: number;              // 最少章节数的分卷
  maxChapterCount: number;              // 最多章节数的分卷

  // 生成信息
  generatedAt: string;                  // 生成时间
}
```

---

## 1.2 输入输出数据结构

### VolumePlanInput（分卷计划输入）

```typescript
interface VolumePlanInput {
  projectId: string;                    // 项目ID
  masterTimeline: MasterTimeline;       // 主时间轴（M08输出）
  storyCore: StoryCore;                 // 故事核心（M02输出）
  totalChapters: number;                // 总章节数
  preferredVolumes?: number;            // 期望卷数（可选）
}
```

---

### VolumeSplitRequest（拆分请求）

```typescript
interface VolumeSplitRequest {
  volumeId: string;                     // 要拆分的分卷ID
  splitChapter: number;                 // 拆分章节号
}
```

**验证**：
- 拆分章节必须在分卷范围内
- 拆分章节不能在边界（首/末章）

---

### VolumeMergeRequest（合并请求）

```typescript
interface VolumeMergeRequest {
  volumeIds: string[];                  // 要合并的分卷ID列表
}
```

**验证**：
- 至少2个分卷
- 分卷必须相邻（按卷号）
- 只能合并连续的分卷序列

---

### VolumeUpdateRequest（更新请求）

```typescript
interface VolumeUpdateRequest {
  name?: string;                        // 新卷名
  theme?: string;                       // 新主题
  mainConflict?: string;                // 新冲突描述
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    VolumePlan ||--o{ Volume : "contains"
    VolumePlan ||--o{ VolumeTransition : "has"
    VolumePlan }o--|| MasterTimeline : "based_on"
    VolumePlan }o--|| StoryCore : "uses"
    Volume ||--o{ CharacterArc : "includes"
    Volume }o--|| TimelineEvent : "climax"
    Volume }o--|| TimelineEvent : "resolution"
    VolumeTransition }o--|| Volume : "from"
    VolumeTransition }o--|| Volume : "to"
```

**关系说明**：

1. **VolumePlan → Volume**：1对多，一个计划包含多个分卷
2. **VolumePlan → VolumeTransition**：1对多，过渡数量 = 分卷数 - 1
3. **Volume → TimelineEvent**：多对1，高潮和结局事件引用时间轴
4. **Volume → CharacterArc**：1对多，每个分卷包含多个角色弧线

---

## 1.4 数据验证

### 分卷计划验证

```python
from pydantic import BaseModel, Field, validator

class VolumePlan(BaseModel):
    id: str = Field(..., regex=r'^vp-[a-f0-9-]+$')
    projectId: str
    volumes: List[Volume]
    transitions: List[VolumeTransition]
    metadata: VolumePlanMetadata
    version: int = Field(default=1, ge=1)
    createdAt: str
    updatedAt: str

    @validator('volumes')
    def validate_volumes(cls, v):
        # 规则1: 至少1个分卷
        if len(v) == 0:
            raise ValueError('至少需要1个分卷')

        # 规则2: 卷号连续
        volume_numbers = [vol.volumeNumber for vol in v]
        expected = list(range(1, len(v) + 1))
        if volume_numbers != expected:
            raise ValueError(f'卷号不连续: {volume_numbers}')

        # 规则3: 章节范围连续且无重叠
        for i in range(1, len(v)):
            prev = v[i - 1]
            curr = v[i]
            if curr.chapterRange[0] != prev.chapterRange[1] + 1:
                raise ValueError(
                    f'分卷{prev.volumeNumber}和{curr.volumeNumber}之间有间隙'
                )

        return v

    @validator('transitions')
    def validate_transitions(cls, v, values):
        volumes = values.get('volumes', [])
        if len(volumes) == 0:
            return v

        # 规则: 过渡数 = 分卷数 - 1
        if len(v) != len(volumes) - 1:
            raise ValueError(
                f'过渡数量不正确: {len(v)}, 期望 {len(volumes) - 1}'
            )

        # 规则: 每个过渡连接相邻分卷
        for i, transition in enumerate(v):
            if (transition.fromVolume != str(i + 1) or
                transition.toVolume != str(i + 2)):
                raise ValueError(
                    f'过渡{i + 1}连接的分卷不正确'
                )

        return v
```

### 分卷验证

```python
class Volume(BaseModel):
    id: str = Field(..., regex=r'^vol-[a-f0-9-]+$')
    volumeNumber: int = Field(..., ge=1)
    name: str = Field(..., min_length=2, max_length=50)
    chapterRange: Tuple[int, int]
    chapterCount: int
    theme: str = Field(..., min_length=2, max_length=20)
    mainConflict: str = Field(..., min_length=5, max_length=200)
    climaxEvent: str
    resolutionEvent: Optional[str] = None
    pacing: VolumePacing
    characterArcs: List[CharacterArc]
    createdAt: str
    updatedAt: str

    @validator('chapterCount')
    def validate_chapter_count(cls, v, values):
        # 章节数必须匹配范围
        if 'chapterRange' in values:
            start, end = values['chapterRange']
            expected = end - start + 1
            if v != expected:
                raise ValueError(
                    f'章节数不匹配: {v}, 期望 {expected}'
                )
        return v

    @validator('chapterCount')
    def validate_chapter_count_range(cls, v):
        # 章节数合理范围
        if v < 50:
            raise ValueError('章节数不能少于50')
        if v > 300:
            raise ValueError('章节数不能超过300')
        return v

    @validator('pacing')
    def validate_pacing(cls, v, values):
        # 节奏分配总和必须等于章节数
        if 'chapterCount' in values:
            total = v.opening + v.development + v.climax + v.resolution
            if total != values['chapterCount']:
                raise ValueError(
                    f'节奏分配总和({total})与章节数({values["chapterCount"]})不匹配'
                )
        return v

    @validator('characterArcs')
    def validate_character_arcs(cls, v):
        # 至少包含主角的弧线
        if len(v) == 0:
            raise ValueError('至少需要一个角色弧线')
        return v
```

### 节奏分配验证

```python
class VolumePacing(BaseModel):
    opening: int = Field(..., ge=0)
    development: int = Field(..., ge=0)
    climax: int = Field(..., ge=0)
    resolution: int = Field(..., ge=0)

    @validator('*')
    def validate_pacing_ratio(cls, v, values):
        # 允许的浮动范围 ±10%
        ratios = {
            'opening': (0.1, 0.3),
            'development': (0.4, 0.6),
            'climax': (0.15, 0.25),
            'resolution': (0.05, 0.15)
        }
        # 这里简化验证，实际需要根据total计算
        return v
```

---

## 1.5 数据持久化

### PostgreSQL 存储结构

```sql
-- 分卷计划表
CREATE TABLE volume_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    volumes JSONB NOT NULL,
    transitions JSONB NOT NULL,
    metadata JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 分卷历史（用于版本控制）
CREATE TABLE volume_plan_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL REFERENCES volume_plans(id),
    version INTEGER NOT NULL,
    data JSONB NOT NULL,
    change_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_volume_plans_project ON volume_plans(project_id);
CREATE INDEX idx_volume_plans_updated ON volume_plans(updated_at DESC);
CREATE INDEX idx_volume_plan_history_plan ON volume_plan_history(plan_id, version);
```

### JSONB 结构示例

```json
{
  "id": "vp-001",
  "projectId": "proj-001",
  "volumes": [
    {
      "id": "vol-001",
      "volumeNumber": 1,
      "name": "崛起篇·初入仙途",
      "chapterRange": [1, 180],
      "chapterCount": 180,
      "theme": "初入仙途",
      "mainConflict": "从凡人到修仙者的转变",
      "climaxEvent": "E-015",
      "resolutionEvent": "E-020",
      "pacing": {
        "opening": 36,
        "development": 90,
        "climax": 36,
        "resolution": 18
      },
      "characterArcs": [
        {
          "characterId": "char-001",
          "characterName": "林凡",
          "startState": "凡人",
          "endState": "练气期圆满",
          "arcType": "growth",
          "keyMoments": ["E-001", "E-005", "E-015"]
        }
      ]
    }
  ],
  "transitions": [
    {
      "id": "trans-001",
      "fromVolume": "1",
      "toVolume": "2",
      "chapter": 180,
      "type": "cliffhanger",
      "description": "就在林凡即将突破筑基的关键时刻，一道恐怖的气息突然降临...",
      "hook": "就在突破的关键时刻...",
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ],
  "metadata": {
    "totalVolumes": 12,
    "totalChapters": 2000,
    "avgChaptersPerVolume": 166,
    "balanceScore": 0.92,
    "chapterRange": [1, 2000],
    "minChapterCount": 150,
    "maxChapterCount": 180,
    "generatedAt": "2024-01-01T00:00:00Z"
  },
  "version": 1,
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-01T00:00:00Z"
}
```

---

## 1.6 数据转换

### 从时间轴到分卷

```python
def timeline_to_volume_plan(
    timeline: MasterTimeline,
    story_core: StoryCore,
    preferred_volumes: Optional[int] = None
) -> VolumePlan:
    """将时间轴转换为分卷计划"""

    # 1. 分析事件密度
    density_map = analyze_event_density(timeline.events)

    # 2. 确定分卷边界
    if preferred_volumes:
        boundaries = determine_boundaries_by_count(
            density_map, timeline.metadata.totalChapters, preferred_volumes
        )
    else:
        boundaries = determine_boundaries_by_density(density_map)

    # 3. 创建分卷
    volumes = []
    for i in range(len(boundaries) - 1):
        start, end = boundaries[i], boundaries[i + 1]
        volume_events = [
            e for e in timeline.events
            if start <= e.chapter <= end
        ]

        volume = Volume(
            id=f"vol-{i + 1:03d}",
            volumeNumber=i + 1,
            chapterRange=[start, end],
            chapterCount=end - start + 1,
            climaxEvent=select_climax(volume_events),
            pacing=calculate_pacing(end - start + 1),
            characterArcs=[generate_protagonist_arc(
                story_core.protagonist, volume_events
            )],
            # ... 其他字段
        )
        volumes.append(volume)

    # 4. 生成过渡
    transitions = [
        generate_transition(volumes[i], volumes[i + 1])
        for i in range(len(volumes) - 1)
    ]

    # 5. 计算元数据
    metadata = calculate_metadata(volumes)

    return VolumePlan(
        id=f"vp-{uuid.uuid4()}",
        volumes=volumes,
        transitions=transitions,
        metadata=metadata,
        version=1,
        createdAt=datetime.now().isoformat(),
        updatedAt=datetime.now().isoformat()
    )
```

---

## 1.7 数据迁移

### 版本升级

```sql
-- v1 -> v2 迁移脚本
-- 添加 balanceScore 字段
ALTER TABLE volume_plans
ADD COLUMN IF NOT EXISTS balance_score FLOAT DEFAULT 0.0;

UPDATE volume_plans
SET balance_score = calculate_balance_score(volumes);
```

### 数据修复

```sql
-- 修复章节数不匹配的记录
UPDATE volume_plans
SET volumes = jsonb_set(
    volumes,
    '{0,chapterCount}',
    (volumes->'0'->>'chapterRange')::jsonb->1 - (volumes->'0'->>'chapterRange')::jsonb->0 + 1
)
WHERE (volumes->'0'->>'chapterCount')::int !=
    ((volumes->'0'->>'chapterRange')::jsonb->1 - (volumes->'0'->>'chapterRange')::jsonb->0 + 1);
```
