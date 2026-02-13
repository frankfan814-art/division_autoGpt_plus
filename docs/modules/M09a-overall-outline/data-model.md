# 数据模型

## 1.1 核心数据结构

### OverallOutline

```typescript
interface OverallOutline {
  id: string;
  projectId: string;
  version: number;
  bookArcs: BookArc[];
  volumeArcs: VolumeArc[];
  stageNodes: StageNode[];
  foreshadowingBaseline: ForeshadowingBaselineItem[];
  createdAt: string;
  updatedAt: string;
}
```

---

### BookArc

```typescript
interface BookArc {
  chapterRange: string; // "1-200"
  goal: string;
  turningPoint: string;
  climax: string;
  resolution: string;
}
```

---

### VolumeArc

```typescript
interface VolumeArc {
  volume: number;
  chapters: string;
  theme: string;
  start: string;
  end: string;
  keyEvents: string[];
}
```

---

### StageNode

```typescript
interface StageNode {
  chapter: number;
  event: string;
  worldState: string;
  characterState: string;
  conflictFocus: string;
}
```

---

### ForeshadowingBaselineItem

```typescript
interface ForeshadowingBaselineItem {
  id: string;
  content: string;
  plantChapter: number;
  resolveChapter: number;
  impact: 'low' | 'medium' | 'high';
}
```

---

### OutlineSnapshot

```typescript
interface OutlineSnapshot {
  id: string;
  projectId: string;
  chapter: number;
  summary: string;
  worldState: string;
  characterState: string;
  createdAt: string;
}
```

---

## 1.2 辅助数据结构

### OutlineInput

```typescript
interface OutlineInput {
  projectId: string;
  storyCore: any;
  masterTimeline: any;
  volumePlan: any;
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    OverallOutline ||--o{ BookArc : "contains"
    OverallOutline ||--o{ VolumeArc : "contains"
    OverallOutline ||--o{ StageNode : "contains"
    OverallOutline ||--o{ ForeshadowingBaselineItem : "contains"
    OverallOutline ||--o{ OutlineSnapshot : "snapshots"
```

---

## 1.4 数据验证

```typescript
const OverallOutlineSchema = {
  id: 'string',
  projectId: 'string',
  version: { type: 'number', min: 1 },
  bookArcs: 'array',
  volumeArcs: 'array'
};
```

---

## 1.5 数据持久化

| 数据类型 | 存储位置 | 格式 |
|----------|----------|------|
| OverallOutline | PostgreSQL | JSONB |
| OutlineSnapshot | PostgreSQL | JSONB |
| 索引字段 | PostgreSQL | BTREE |
