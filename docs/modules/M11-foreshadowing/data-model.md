# 数据模型

## 1.1 核心数据结构

### Foreshadowing

```typescript
interface Foreshadowing {
  id: string;                    // 伏笔唯一标识 (F-XXX)
  type: 'plot' | 'character' | 'world' | 'item';
  content: string;               // 伏笔内容描述
  status: 'pending' | 'planted' | 'hinted' | 'resolved' | 'expired' | 'abandoned';
  
  // 规划信息
  plantedAtChapter: number;      // 计划埋设章节
  plannedResolveChapter: number; // 计划回收章节
  
  // 执行信息
  actualPlantChapter?: number;   // 实际埋设章节
  actualResolveChapter?: number; // 实际回收章节
  hintChapters?: number[];       // 提示章节列表
  
  // 元信息
  priority: 'high' | 'medium' | 'low';
  impact: 'critical' | 'major' | 'minor';
  relatedCharacters?: string[];  // 相关角色ID
  relatedFactions?: string[];    // 相关势力ID
  
  // 追溯信息
  version: number;
  createdAt: string;
  updatedAt: string;
  notes?: string;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 伏笔唯一标识，格式 F-XXX |
| type | enum | 是 | - | 伏笔类型 |
| content | string | 是 | - | 伏笔内容描述 |
| status | enum | 是 | 'pending' | 当前状态 |
| plantedAtChapter | number | 是 | - | 计划埋设章节 |
| plannedResolveChapter | number | 是 | - | 计划回收章节 |
| actualPlantChapter | number | 否 | - | 实际埋设章节 |
| actualResolveChapter | number | 否 | - | 实际回收章节 |
| hintChapters | number[] | 否 | [] | 提示章节列表 |
| priority | enum | 是 | 'medium' | 优先级 |
| impact | enum | 是 | 'minor' | 影响程度 |
| relatedCharacters | string[] | 否 | [] | 相关角色ID |
| relatedFactions | string[] | 否 | [] | 相关势力ID |

**使用场景**：伏笔计划、章节规格注入、状态追踪。

---

### ForeshadowingPlan

```typescript
interface ForeshadowingPlan {
  projectId: string;
  foreshadowings: Foreshadowing[];
  statistics: {
    total: number;
    byType: Record<string, number>;
    byStatus: Record<string, number>;
    byVolume: Record<string, number>;
  };
  version: number;
  createdAt: string;
  updatedAt: string;
}
```

---

## 1.2 辅助数据结构

### ForeshadowingInstruction

```typescript
interface ForeshadowingInstruction {
  foreshadowingId: string;
  action: 'plant' | 'hint' | 'resolve';
  chapterNumber: number;
  description: string;
  constraints?: string[];
  examples?: string[];
}
```

### ForeshadowingStateTransition

```typescript
interface ForeshadowingStateTransition {
  foreshadowingId: string;
  fromStatus: string;
  toStatus: string;
  chapterNumber: number;
  reason?: string;
  timestamp: string;
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    ForeshadowingPlan ||--o{ Foreshadowing : "contains"
    Foreshadowing ||--o{ ForeshadowingStateTransition : "has"
    Foreshadowing }o--|| Character : "relates"
    Foreshadowing }o--|| Faction : "relates"
```

---

## 1.4 数据验证

```typescript
const ForeshadowingSchema = {
  id: { type: 'string', pattern: '^F-\\d{3}$' },
  type: ['plot', 'character', 'world', 'item'],
  status: ['pending', 'planted', 'hinted', 'resolved', 'expired', 'abandoned'],
  plantedAtChapter: { type: 'number', min: 1 },
  plannedResolveChapter: { type: 'number', min: 1 },
  priority: ['high', 'medium', 'low'],
  impact: ['critical', 'major', 'minor']
};
```

**验证规则**：
| 规则 | 描述 |
|------|------|
| ID格式 | 必须匹配 F-XXX 格式 |
| 章节序 | 回收章节必须大于埋设章节 |
| 状态流转 | 状态流转必须符合状态机 |

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 |
|----------|----------|------|
| Foreshadowing | PostgreSQL | JSONB |
| ForeshadowingPlan | PostgreSQL | JSONB |
| 状态历史 | PostgreSQL | 表 |

### 索引设计

```sql
CREATE INDEX idx_foreshadowing_status ON foreshadowings(status);
CREATE INDEX idx_foreshadowing_chapter ON foreshadowings(planted_at_chapter, planned_resolve_chapter);
CREATE INDEX idx_foreshadowing_project ON foreshadowings(project_id);
```

---

## 1.6 数据迁移

- 伏笔状态变更需保留历史记录
- 删除伏笔需软删除（标记为 abandoned）
