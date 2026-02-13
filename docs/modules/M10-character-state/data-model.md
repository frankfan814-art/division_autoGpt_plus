# 数据模型

## 1.1 核心数据结构

### CharacterState

```typescript
interface CharacterState {
  id: string;
  characterId: string;
  
  // 基础属性
  name: string;
  realm: string;                 // 当前境界
  subRealm?: string;             // 小境界（初期/中期/后期/圆满）
  age: number;
  location: string;              // 当前位置
  faction?: string;              // 所属势力
  
  // 状态属性
  status: 'active' | 'inactive' | 'dead' | 'missing';
  health: 'healthy' | 'injured' | 'critical';
  mentalState: string;           // 心理状态描述
  
  // 关系网络
  relationships: Record<string, RelationType>;  // 角色ID -> 关系类型
  
  // 目标与动机
  currentGoals: string[];
  motivation: string;
  
  // 能力与装备
  techniques?: string[];         // 已学功法
  items?: string[];              // 持有物品
  
  // 元信息
  lastAppearedChapter: number;
  chapter: number;               // 当前状态对应的章节
  updatedAt: string;
}
```

**关系类型**：
```typescript
type RelationType = 
  | 'self'           // 自己
  | 'family'         // 亲人
  | 'friend'         // 朋友
  | 'mentor'         // 师父
  | 'disciple'       // 弟子
  | 'ally'           // 盟友
  | 'neutral'        // 中立
  | 'rival'          // 竞争对手
  | 'enemy'          // 敌人
  | 'nemesis'        // 宿敌
  | 'stranger';      // 陌生人
```

---

## 1.2 辅助数据结构

### CharacterStateSnapshot

```typescript
interface CharacterStateSnapshot {
  chapterNumber: number;
  states: Record<string, CharacterState>;
  createdAt: string;
}
```

### CharacterStateTransition

```typescript
interface CharacterStateTransition {
  characterId: string;
  fromChapter: number;
  toChapter: number;
  changes: StateChange[];
  reason?: string;
}

interface StateChange {
  field: string;
  oldValue: any;
  newValue: any;
  confidence: number;
}
```

### RelationshipGraph

```typescript
interface RelationshipGraph {
  nodes: {
    id: string;
    name: string;
    faction?: string;
  }[];
  edges: {
    from: string;
    to: string;
    type: RelationType;
    weight: number;  // 关系强度 -1~1
  }[];
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    Character ||--o{ CharacterState : "has"
    CharacterState ||--o{ CharacterStateTransition : "transitions"
    CharacterState }o--|| Faction : "belongs"
    CharacterState }o--o{ CharacterState : "relates"
```

---

## 1.4 数据验证

```typescript
const CharacterStateSchema = {
  id: 'string',
  characterId: 'string',
  realm: 'string',
  age: { type: 'number', min: 0 },
  status: ['active', 'inactive', 'dead', 'missing'],
  health: ['healthy', 'injured', 'critical']
};
```

**验证规则**：
| 规则 | 描述 |
|------|------|
| 境界单调性 | 新境界必须 >= 旧境界 |
| 死亡检查 | status=dead 后禁止状态变更 |
| 位置合理性 | 位置变更需符合时间约束 |

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 |
|----------|----------|------|
| CharacterState | PostgreSQL | JSONB |
| StateSnapshot | 文件存储 | JSON |
| TransitionLog | PostgreSQL | 表 |

### 索引设计

```sql
CREATE INDEX idx_character_state_character ON character_states(character_id);
CREATE INDEX idx_character_state_chapter ON character_states(chapter);
CREATE INDEX idx_character_state_location ON character_states(location);
```

---

## 1.6 数据迁移

- 每个角色保留所有章节的状态快照
- 状态变更有日志记录
- 删除角色需软删除
