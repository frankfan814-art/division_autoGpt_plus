# API 接口文档

## 1.1 REST API 端点

### POST /api/v1/timeline/generate

生成主线时间轴。

**请求体**：
```json
{
  "projectId": "proj-001",
  "storyCore": {
    "title": "仙途漫漫",
    "mainConflict": "主角寻找失踪的父亲，逐步揭开世界真相",
    "protagonist": {
      "name": "林凡",
      "gender": "男",
      "initialAge": 16,
      "initialRealm": "凡人",
      "personality": ["坚韧", "聪明", "谨慎"],
      "background": "孤儿，被神秘老人抚养长大"
    },
    "worldView": "修仙世界，实力为尊，隐藏着上古秘辛",
    "theme": "成长、探索、复仇"
  },
  "cultivationSystem": {
    "realms": [
      {"name": "练气期", "levels": 9, "description": "引气入体"},
      {"name": "筑基期", "levels": 3, "description": "铸造道基"},
      {"name": "金丹期", "levels": 3, "description": "结成金丹"},
      {"name": "元婴期", "levels": 3, "description": "元婴出窍"}
    ]
  },
  "factions": [
    {
      "id": "faction-001",
      "name": "青云宗",
      "type": "正道",
      "strength": "中等",
      "relationship": "neutral"
    }
  ],
  "totalChapters": 2000
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "tl-001",
    "projectId": "proj-001",
    "events": [
      {
        "id": "E-001",
        "type": "breakthrough",
        "name": "突破练气期",
        "description": "主角成功引气入体，踏入修炼之路",
        "chapter": 50,
        "approximateChapter": 50,
        "importance": "critical",
        "impact": ["protagonist"],
        "status": "planned",
        "createdAt": "2024-01-01T00:00:00Z",
        "updatedAt": "2024-01-01T00:00:00Z"
      }
    ],
    "milestones": [
      {
        "id": "M-001",
        "name": "突破练气期",
        "chapter": 50,
        "type": "realm_breakthrough",
        "description": "主角踏入修炼之路",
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
}
```

**错误响应**：
```json
{
  "success": false,
  "error": {
    "code": "TIMELINE_VALIDATION_FAILED",
    "message": "时间轴验证失败",
    "details": [
      {
        "type": "causality_inversion",
        "description": "事件 E-005 的前置事件 E-003 章节号不小于当前事件",
        "affectedEvents": ["E-003", "E-005"]
      }
    ]
  }
}
```

---

### GET /api/v1/timeline/{timelineId}

获取指定时间轴详情。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |

**响应**：
```json
{
  "success": true,
  "data": {
    // 与 POST /api/v1/timeline/generate 响应中的 data 结构相同
  }
}
```

---

### GET /api/v1/timeline/project/{projectId}

获取项目的时间轴列表。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| pageSize | int | 否 | 10 | 每页数量 |
| version | int | 否 | - | 版本号 |

**响应**：
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "tl-001",
        "projectId": "proj-001",
        "version": 1,
        "metadata": {
          "totalEvents": 300,
          "chapterRange": [1, 2000]
        },
        "createdAt": "2024-01-01T00:00:00Z",
        "updatedAt": "2024-01-01T00:00:00Z"
      }
    ],
    "total": 1,
    "page": 1,
    "pageSize": 10
  }
}
```

---

### POST /api/v1/timeline/{timelineId}/events

向时间轴添加事件。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |

**请求体**：
```json
{
  "type": "battle",
  "name": "青云宗大比",
  "description": "主角参加宗门大比，获得第一名",
  "chapter": 120,
  "approximateChapter": 120,
  "importance": "major",
  "impact": ["protagonist", "faction-001"],
  "location": "青云宗演武场",
  "prerequisites": ["E-001"],
  "relatedEvents": []
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "E-101",
    "type": "battle",
    "name": "青云宗大比",
    "description": "主角参加宗门大比，获得第一名",
    "chapter": 120,
    "approximateChapter": 120,
    "importance": "major",
    "impact": ["protagonist", "faction-001"],
    "location": "青云宗演武场",
    "prerequisites": ["E-001"],
    "relatedEvents": [],
    "status": "planned",
    "createdAt": "2024-01-01T01:00:00Z",
    "updatedAt": "2024-01-01T01:00:00Z"
  }
}
```

---

### PUT /api/v1/timeline/events/{eventId}

调整事件章节或属性。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| eventId | string | 是 | 事件ID |

**请求体**：
```json
{
  "chapter": 125,
  "description": "主角参加宗门大比，击败对手，获得第一名",
  "status": "occurred"
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "E-101",
    "type": "battle",
    "name": "青云宗大比",
    "description": "主角参加宗门大比，击败对手，获得第一名",
    "chapter": 125,
    "approximateChapter": 120,
    "importance": "major",
    "impact": ["protagonist", "faction-001"],
    "location": "青云宗演武场",
    "prerequisites": ["E-001"],
    "relatedEvents": [],
    "status": "occurred",
    "createdAt": "2024-01-01T01:00:00Z",
    "updatedAt": "2024-01-01T02:00:00Z"
  }
}
```

---

### DELETE /api/v1/timeline/events/{eventId}

删除事件（软删除）。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| eventId | string | 是 | 事件ID |

**请求体**：
```json
{
  "reason": "剧情调整，该事件不再需要"
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "E-101",
    "deleted": true,
    "deletedAt": "2024-01-01T03:00:00Z",
    "reason": "剧情调整，该事件不再需要"
  }
}
```

---

### GET /api/v1/timeline/{timelineId}/events/range

获取章节范围内的事件。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| startChapter | int | 是 | - | 起始章节 |
| endChapter | int | 是 | - | 结束章节 |
| importance | string | 否 | - | 过滤重要程度 |
| type | string | 否 | - | 过滤事件类型 |

**响应**：
```json
{
  "success": true,
  "data": {
    "events": [
      {
        "id": "E-001",
        "type": "breakthrough",
        "name": "突破练气期",
        "chapter": 50,
        "importance": "critical"
      }
    ],
    "total": 15
  }
}
```

---

### POST /api/v1/timeline/{timelineId}/validate

验证时间轴一致性。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |

**请求体**：
```json
{
  "autoFix": true
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "isValid": false,
    "issues": [
      {
        "type": "causality_inversion",
        "description": "事件 E-005 的前置事件 E-003 章节号不小于当前事件",
        "affectedEvents": ["E-003", "E-005"],
        "autoFixable": true
      }
    ],
    "canAutoFix": true,
    "fixedAt": "2024-01-01T04:00:00Z"
  }
}
```

---

### POST /api/v1/timeline/{timelineId}/milestones

添加里程碑。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |

**请求体**：
```json
{
  "name": "结成金丹",
  "chapter": 800,
  "type": "realm_breakthrough",
  "description": "主角历经磨难，终于结成金丹"
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "M-003",
    "name": "结成金丹",
    "chapter": 800,
    "type": "realm_breakthrough",
    "description": "主角历经磨难，终于结成金丹",
    "achieved": false,
    "createdAt": "2024-01-01T05:00:00Z"
  }
}
```

---

### PUT /api/v1/timeline/milestones/{milestoneId}

更新里程碑状态。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| milestoneId | string | 是 | 里程碑ID |

**请求体**：
```json
{
  "achieved": true
}
```

**响应**：
```json
{
  "success": true,
  "data": {
    "id": "M-003",
    "name": "结成金丹",
    "chapter": 800,
    "type": "realm_breakthrough",
    "description": "主角历经磨难，终于结成金丹",
    "achieved": true,
    "achievedAt": "2024-01-01T06:00:00Z",
    "createdAt": "2024-01-01T05:00:00Z",
    "updatedAt": "2024-01-01T06:00:00Z"
  }
}
```

---

## 1.2 WebSocket 接口

### WS /api/v1/timeline/{timelineId}/stream

实时推送时间轴更新事件。

**连接参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| timelineId | string | 是 | 时间轴ID |
| token | string | 是 | 认证令牌 |

**事件类型**：

**event.created** - 新事件创建
```json
{
  "type": "event.created",
  "data": {
    "eventId": "E-101",
    "timelineId": "tl-001",
    "event": { /* 事件详情 */ },
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

**event.updated** - 事件更新
```json
{
  "type": "event.updated",
  "data": {
    "eventId": "E-101",
    "timelineId": "tl-001",
    "changes": {
      "chapter": { "from": 120, "to": 125 },
      "status": { "from": "planned", "to": "occurred" }
    },
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

**event.deleted** - 事件删除
```json
{
  "type": "event.deleted",
  "data": {
    "eventId": "E-101",
    "timelineId": "tl-001",
    "reason": "剧情调整",
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

**milestone.achieved** - 里程碑达成
```json
{
  "type": "milestone.achieved",
  "data": {
    "milestoneId": "M-003",
    "timelineId": "tl-001",
    "chapter": 800,
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

---

## 1.3 内部服务接口

### TimelineGenerator.generate()

```python
async def generate_timeline(
    story_core: StoryCore,
    cultivation_system: CultivationSystem,
    factions: List[Faction],
    total_chapters: int,
    project_id: str
) -> MasterTimeline:
    """生成主线时间轴

    Args:
        story_core: 故事核心设定
        cultivation_system: 修炼体系
        factions: 势力列表
        total_chapters: 总章节数
        project_id: 项目ID

    Returns:
        MasterTimeline: 生成的主线时间轴

    Raises:
        TimelineValidationError: 时间轴验证失败
        LLMError: LLM调用失败
    """
    pass
```

### EventService.add_event()

```python
async def add_event(
    timeline_id: str,
    event_data: EventCreateRequest
) -> TimelineEvent:
    """添加事件到时间轴

    Args:
        timeline_id: 时间轴ID
        event_data: 事件创建请求

    Returns:
        TimelineEvent: 创建的事件

    Raises:
        TimelineNotFoundError: 时间轴不存在
        EventValidationError: 事件验证失败
    """
    pass
```

### EventService.adjust_event()

```python
async def adjust_event(
    event_id: str,
    adjustments: EventAdjustmentRequest
) -> TimelineEvent:
    """调整事件属性

    Args:
        event_id: 事件ID
        adjustments: 调整内容

    Returns:
        TimelineEvent: 调整后的事件

    Raises:
        EventNotFoundError: 事件不存在
        InvalidStateTransitionError: 非法状态流转
    """
    pass
```

### TimelineValidator.validate()

```python
async def validate_timeline(
    timeline_id: str,
    auto_fix: bool = False
) -> ValidationResult:
    """验证时间轴一致性

    Args:
        timeline_id: 时间轴ID
        auto_fix: 是否自动修复

    Returns:
        ValidationResult: 验证结果

    Raises:
        TimelineNotFoundError: 时间轴不存在
    """
    pass
```

---

## 1.4 错误码

| 错误码 | HTTP状态 | 说明 |
|--------|----------|------|
| TIMELINE_NOT_FOUND | 404 | 时间轴不存在 |
| EVENT_NOT_FOUND | 404 | 事件不存在 |
| TIMELINE_VALIDATION_FAILED | 400 | 时间轴验证失败 |
| INVALID_STATE_TRANSITION | 400 | 非法状态流转 |
| EVENT_DEPENDENCY_CYCLE | 400 | 事件依赖循环 |
| EVENT_DENSITY_ERROR | 400 | 事件密度异常 |
| LLM_ERROR | 500 | LLM调用失败 |
| INTERNAL_ERROR | 500 | 内部错误 |

**错误响应格式**：
```json
{
  "success": false,
  "error": {
    "code": "TIMELINE_NOT_FOUND",
    "message": "时间轴不存在",
    "details": {
      "timelineId": "tl-999"
    },
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

---

## 1.5 限流规则

| 端点类型 | 限流 |
|----------|------|
| 生成时间轴 | 10次/小时 |
| 添加事件 | 100次/分钟 |
| 更新事件 | 200次/分钟 |
| 查询接口 | 1000次/分钟 |

---

## 1.6 API 版本管理

- 当前版本：v1
- 版本策略：URL路径版本 (/api/v1/...)
- 弃用通知：提前30天通知
- 弃用期限：新版本发布后90天
