# 数据模型

## 1.1 核心数据结构

### ChapterContent

```typescript
interface ChapterContent {
  id: string;
  projectId: string;
  chapterNumber: number;
  title: string;
  content: string;
  metadata: {
    emotions: string[];
    conflicts: string[];
    foreshadowing: { plant: string[]; resolve: string[] };
    lastEditedBy?: string;      // 人工编辑者ID
    lastEditedAt?: string;
  };
  citations: string[];
  version: number;
  status: 'draft' | 'approved' | 'published';
  createdAt: string;
  editHistory?: ChapterEdit[];  // 人工编辑历史
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 章节唯一标识 |
| projectId | string | 是 | - | 项目ID |
| chapterNumber | number | 是 | - | 章节号 |
| title | string | 是 | - | 章节标题 |
| content | string | 是 | - | 正文内容 |
| metadata | object | 是 | - | 情绪、冲突、伏笔信息 |
| citations | string[] | 是 | [] | 引用的设定/事实ID |
| version | number | 是 | 1 | 版本号 |
| status | enum | 是 | 'draft' | 章节状态 |

**使用场景**：章节存储、质量审核输入、发布与回溯。

---

## 1.2 辅助数据结构

### ChapterGenerationInput

```typescript
interface ChapterGenerationInput {
  chapterSpec: any;
  characterState: any;
  foreshadowingPlan: any;
  retrievedFacts: any[];
  previousSummaries: string[];
}
```

### GenerationMetrics

```typescript
interface GenerationMetrics {
  llmModel: string;
  promptTokens: number;
  completionTokens: number;
  durationMs: number;
  cost: number;
}

### ChapterEdit

```typescript
interface ChapterEdit {
  editorId: string;
  editorRole: 'author' | 'editor' | 'admin';
  reason?: string;
  patchSummary: string;
  editedAt: string;
  version: number;
}
```
```

---

## 1.3 数据关系

```mermaid
erDiagram
  ChapterContent ||--o{ GenerationMetrics : "has"
```

---

## 1.4 数据验证

```typescript
const ChapterContentSchema = {
  id: 'string',
  projectId: 'string',
  chapterNumber: { type: 'number', min: 1 },
  status: ['draft', 'approved', 'published']
};
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 |
|----------|----------|------|
| ChapterContent | 文件存储/S3 | Markdown/JSON |
| 元信息 | PostgreSQL | JSONB |
| 缓存 | Redis | Hash |

### 数据迁移

- 每章保留至少3个版本。
