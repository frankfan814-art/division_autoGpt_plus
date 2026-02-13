# API 接口

## 1.1 模块 API

### POST /api/character-state/initialize

初始化人物状态机。

**请求**：
```json
{
  "projectId": "string",
  "characters": [],
  "factions": [],
  "cultivationSystem": {}
}
```

**响应**：
```json
{
  "states": {},
  "characterCount": 10
}
```

---

### GET /api/character-state/{projectId}/character/{characterId}

获取角色的当前状态。

**响应**：
```json
{
  "id": "string",
  "characterId": "string",
  "name": "string",
  "realm": "筑基初期",
  "location": "青云宗",
  "relationships": {},
  "chapter": 100
}
```

---

### GET /api/character-state/{projectId}/character/{characterId}/chapter/{chapterNumber}

获取角色在指定章节的状态。

**响应**：
```json
{
  "id": "string",
  "characterId": "string",
  "chapter": 50,
  "name": "string",
  "realm": "炼气圆满"
}
```

---

### POST /api/character-state/{projectId}/update

根据章节内容更新人物状态。

**请求**：
```json
{
  "chapterNumber": 101,
  "chapterContent": "string"
}
```

**响应**：
```json
{
  "updated": 5,
  "skipped": 3,
  "conflicts": []
}
```

---

### GET /api/character-state/{projectId}/relationship-graph/{characterId}

获取角色的关系图。

**响应**：
```json
{
  "nodes": [],
  "edges": []
}
```

---

### GET /api/character-state/{projectId}/all/{chapterNumber}

获取指定章节所有角色的状态。

**响应**：
```json
{
  "chapterNumber": 100,
  "states": {}
}
```

---

## 1.2 内部服务接口

### getCharacterState

```python
async def get_character_state(
    project_id: str,
    character_id: str,
    chapter_number: Optional[int] = None
) -> CharacterState:
    """获取角色状态"""
  # 1. 若 chapter_number 为空，返回最新状态
  # 2. 否则返回对应章节快照
  # 3. 若不存在，抛出 NotFoundError
  ...
```

### updateCharacterStates

```python
async def update_character_states(
    project_id: str,
    chapter_number: int,
    chapter_content: str
) -> List[CharacterState]:
    """批量更新角色状态"""
  # 1. 解析章节涉及角色
  # 2. 对每个角色执行状态抽取与校验
  # 3. 保存状态与快照
  ...
```

### getRelationshipGraph

```python
async def get_relationship_graph(
    project_id: str,
    character_id: str,
    chapter_number: int
) -> RelationshipGraph:
    """获取关系图"""
  # 1. 拉取角色在指定章节的关系边
  # 2. 组装为图结构
  # 3. 返回节点/边
  ...
```

---

## 1.3 事件订阅

### 角色状态变更事件

```typescript
interface CharacterStateChangedEvent {
  eventType: 'character.state_changed';
  characterId: string;
  changes: StateChange[];
  chapterNumber: number;
  timestamp: string;
}
```

### 角色死亡事件

```typescript
interface CharacterDiedEvent {
  eventType: 'character.died';
  characterId: string;
  chapterNumber: number;
  reason?: string;
  timestamp: string;
}
```
