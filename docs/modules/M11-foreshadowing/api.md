# API 接口

## 1.1 模块 API

### POST /api/foreshadowing/plan

生成全书伏笔计划。

**请求**：
```json
{
  "projectId": "string",
  "volumePlan": {},
  "masterTimeline": {},
  "storyCore": {}
}
```

**响应**：
```json
{
  "planId": "string",
  "foreshadowings": [],
  "statistics": {}
}
```

---

### GET /api/foreshadowing/{projectId}

获取项目的伏笔计划。

**响应**：
```json
{
  "projectId": "string",
  "foreshadowings": [],
  "statistics": {}
}
```

---

### PUT /api/foreshadowing/{foreshadowingId}

更新伏笔信息。

**请求**：
```json
{
  "content": "string",
  "plantedAtChapter": 100,
  "plannedResolveChapter": 500
}
```

---

### GET /api/foreshadowing/{projectId}/chapter/{chapterNumber}

获取指定章节的伏笔指令。

**响应**：
```json
{
  "chapterNumber": 100,
  "instructions": [
    {
      "foreshadowingId": "F-001",
      "action": "plant",
      "description": "埋下主角身世线索",
      "priority": "high"
    }
  ]
}
```

---

### POST /api/foreshadowing/{foreshadowingId}/state

更新伏笔状态。

**请求**：
```json
{
  "status": "planted",
  "chapterNumber": 100,
  "notes": "string"
}
```

---

## 1.2 内部服务接口

### generateForeshadowingPlan

```python
async def generate_foreshadowing_plan(
    volume_plan: VolumePlan,
    master_timeline: MasterTimeline,
    story_core: StoryCore
) -> ForeshadowingPlan:
    """生成伏笔计划"""
  # 1. 识别关键事件
  # 2. 生成伏笔候选
  # 3. 分配埋设/回收章节
  # 4. 校验一致性并持久化
  ...
```

### getChapterInstructions

```python
async def get_chapter_instructions(
    project_id: str,
    chapter_number: int
) -> List[ForeshadowingInstruction]:
    """获取章节伏笔指令"""
  # 1. 查询本章计划内伏笔
  # 2. 生成埋设/提示/回收指令
  # 3. 返回按优先级排序的指令
  ...
```

### updateForeshadowingState

```python
async def update_foreshadowing_state(
    foreshadowing_id: str,
    new_status: ForeshadowingStatus,
    chapter_number: int
) -> Foreshadowing:
    """更新伏笔状态"""
    pass
```

---

## 1.3 事件订阅

### 伏笔状态变更事件

```typescript
interface ForeshadowingStateChangedEvent {
  eventType: 'foreshadowing.state_changed';
  foreshadowingId: string;
  fromStatus: string;
  toStatus: string;
  chapterNumber: number;
  timestamp: string;
}
```

### 伏笔过期警告

```typescript
interface ForeshadowingExpiredEvent {
  eventType: 'foreshadowing.expired';
  foreshadowingId: string;
  plannedChapter: number;
  currentChapter: number;
  timestamp: string;
}
```
