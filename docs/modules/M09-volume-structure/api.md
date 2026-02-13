# API 接口文档

## 1.1 REST API 端点

### POST /api/v1/volume/plan/generate

生成分卷计划。

**请求体**：
```json
{
  "projectId": "proj-001",
  "masterTimeline": {
    "id": "tl-001",
    "events": [
      {
        "id": "E-001",
        "type": "breakthrough",
        "name": "突破练气期",
        "chapter": 50,
        "importance": "critical"
      }
    ],
    "milestones": [],
    "phaseTransitions": []
  },
  "storyCore": {
    "title": "仙途漫漫",
    "mainConflict": "主角寻找失踪的父亲，逐步揭开世界真相",
    "protagonist": {
      "name": "林凡",
      "initialAge": 16,
      "initialRealm": "凡人"
    }
  },
  "totalChapters": 2000,
  "preferredVolumes": 12
}
```

**响应**：
```json
{
  "success": true,
  "data": {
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
            "startState": "凡人",
            "endState": "练气期"
          }
        ],
        "createdAt": "2024-01-01T00:00:00Z",
        "updatedAt": "2024-01-01T00:00:00Z"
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
      "balanceScore": 0.92
    },
    "version": 1,
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z"
  }
}
```

---

### GET /api/v1/volume/plan/{projectId}

获取项目的分卷计划。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |

**响应**：
```json
{
  "success": true,
  "data": {
    // 与 POST /api/v1/volume/plan/generate 响应中的 data 结构相同
  }
}
```

---

### GET /api/v1/volume/plan/{planId}

获取指定分卷计划详情。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| planId | string | 是 | 计划ID |

**响应**：
```json
{
  "success": true,
  "data": {
    // 与 POST /api/v1/volume/plan/generate 响应中的 data 结构相同
  }
}
```

---

### GET /api/v1/volume/{volumeId}

获取指定分卷详情。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| volumeId | string | 是 | 分卷ID |

**响应**：
```json
{
  "success": true,
  "data": {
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
        "startState": "凡人",
        "endState": "练气期"
      }
    ]
  }
}
```

---

### POST /api/v1/volume/{volumeId}/split

拆分分卷。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| volumeId | string | 是 | 分卷ID |

**请求体**：
```json
{
  "splitChapter": 90
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "vp-001",
    "volumes": [
      {
        "id": "vol-001a",
        "volumeNumber": 1,
        "chapterRange": [1, 90],
        "chapterCount": 90,
        "theme": "崛起篇·初入仙途（上）"
      },
      {
        "id": "vol-001b",
        "volumeNumber": 2,
        "chapterRange": [91, 180],
        "chapterCount": 90,
        "theme": "崛起篇·初入仙途（下）"
      }
    ],
    "transitions": [...],
    "metadata": {
      "totalVolumes": 13
    }
  }
}
```

---

### POST /api/v1/volume/merge

合并分卷。

**请求体**：
```json
{
  "volumeIds": ["vol-001", "vol-002"]
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "vp-001",
    "volumes": [
      {
        "id": "vol-001",
        "volumeNumber": 1,
        "chapterRange": [1, 360],
        "chapterCount": 360,
        "theme": "崛起篇"
      }
    ],
    "transitions": [...]
  }
}
```

---

### PUT /api/v1/volume/{volumeId}

更新分卷属性。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| volumeId | string | 是 | 分卷ID |

**请求体**：
```json
{
  "name": "崛起篇·初入仙途（修订）",
  "theme": "初入仙途",
  "mainConflict": "从凡人到修仙者的转变与成长"
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "vol-001",
    "volumeNumber": 1,
    "name": "崛起篇·初入仙途（修订）",
    "chapterRange": [1, 180],
    "chapterCount": 180,
    "theme": "初入仙途",
    "mainConflict": "从凡人到修仙者的转变与成长"
  }
}
```

---

### POST /api/v1/volume/plan/{planId}/validate

验证分卷计划平衡度。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| planId | string | 是 | 计划ID |

**请求体**：
```json
{
  "autoRebalance": true
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "isValid": true,
    "balanceScore": 0.92,
    "issues": [],
    "adjustedVolumes": []
  }
}
```

---

## 1.2 WebSocket 接口

### WS /api/v1/volume/plan/{planId}/stream

实时推送分卷计划更新事件。

**事件类型**：

**volume.created** - 新分卷创建
```json
{
  "type": "volume.created",
  "data": {
    "volumeId": "vol-001",
    "planId": "vp-001",
    "volume": { /* 分卷详情 */ },
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

**volume.split** - 分卷拆分
```json
{
  "type": "volume.split",
  "data": {
    "originalVolumeId": "vol-001",
    "newVolumes": ["vol-001a", "vol-001b"],
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

**transition.generated** - 过渡钩子生成
```json
{
  "type": "transition.generated",
  "data": {
    "transitionId": "trans-001",
    "fromVolume": "1",
    "toVolume": "2",
    "hook": "就在突破的关键时刻...",
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

---

## 1.3 内部服务接口

### VolumePlanner.generate_volume_plan()

```python
async def generate_volume_plan(
    master_timeline: MasterTimeline,
    story_core: StoryCore,
    total_chapters: int,
    project_id: str,
    preferred_volumes: Optional[int] = None
) -> VolumePlan:
    """生成分卷计划

    Args:
        master_timeline: 主时间轴（M08生成）
        story_core: 故事核心
        total_chapters: 总章节数
        project_id: 项目ID
        preferred_volumes: 期望卷数（可选）

    Returns:
        VolumePlan: 完整的分卷计划

    Raises:
        VolumeBalanceError: 平衡度检查失败
        ThemeGenerationError: 主题生成失败
    """
    pass
```

### VolumePlanner.split_volume()

```python
async def split_volume(
    volume_id: str,
    split_chapter: int
) -> VolumePlan:
    """拆分分卷

    Args:
        volume_id: 要拆分的分卷ID
        split_chapter: 拆分章节号

    Returns:
        VolumePlan: 更新后的分卷计划

    Raises:
        VolumeSplitError: 拆分点不在分卷范围内
    """
    pass
```

### VolumePlanner.merge_volumes()

```python
async def merge_volumes(
    volume_ids: List[str]
) -> VolumePlan:
    """合并分卷

    Args:
        volume_ids: 要合并的分卷ID列表

    Returns:
        VolumePlan: 更新后的分卷计划

    Raises:
        VolumeMergeError: 分卷不相邻
    """
    pass
```

---

## 1.4 错误码

| 错误码 | HTTP状态 | 说明 |
|--------|----------|------|
| VOLUME_PLAN_NOT_FOUND | 404 | 分卷计划不存在 |
| VOLUME_NOT_FOUND | 404 | 分卷不存在 |
| INVALID_SPLIT_POINT | 400 | 拆分点不在范围内 |
| VOLUMES_NOT_ADJACENT | 400 | 分卷不相邻，无法合并 |
| BALANCE_CHECK_FAILED | 400 | 平衡度检查失败 |
| THEME_GENERATION_FAILED | 500 | 主题生成失败 |

**错误响应格式**：
```json
{
  "success": false,
  "error": {
    "code": "INVALID_SPLIT_POINT",
    "message": "拆分章节不在分卷范围内",
    "details": {
      "volumeId": "vol-001",
      "splitChapter": 250,
      "chapterRange": [1, 180]
    },
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

---

## 1.5 限流规则

| 端点类型 | 限流 |
|----------|------|
| 生成分卷计划 | 5次/小时 |
| 拆分/合并分卷 | 20次/分钟 |
| 更新分卷 | 50次/分钟 |
| 查询接口 | 500次/分钟 |

---

## 1.6 API 版本管理

- 当前版本：v1
- 版本策略：URL路径版本 (/api/v1/...)
- 弃用通知：提前30天通知
- 弃用期限：新版本发布后90天
