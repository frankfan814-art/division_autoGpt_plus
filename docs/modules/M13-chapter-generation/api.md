# M13 - 章节生成器 - API 设计

## 1.1 公开接口

### REST API

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateChapter | 生成章节正文 | ChapterGenerationInput | ChapterContent |
| getChapter | 获取章节内容 | GetChapterRequest | ChapterContent |
| updateChapter | 更新章节内容 | UpdateChapterRequest | ChapterContent |
| deleteChapter | 删除章节 | DeleteChapterRequest | SuccessResponse |
| listChapters | 列出项目章节 | ListChaptersRequest | ChapterList |
| getChapterMetadata | 获取章节元信息 | GetMetadataRequest | ChapterMetadata |

### 详细定义

#### POST /api/chapter/generate

生成章节正文。

```typescript
async generateChapter(params: ChapterGenerationInput): Promise<ChapterContent> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| chapterSpec | ChapterSpec | 是 | 章节规格（来自M12） |
| previousSummaries | string[] | 否 | 前几章摘要列表 |
| retrievalOptions | RetrievalOptions | 否 | RAG检索选项 |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 章节ID |
| projectId | string | 项目ID |
| chapterNumber | number | 章节号 |
| title | string | 章节标题 |
| content | string | 正文内容（约3000字） |
| metadata | ChapterMetadata | 章节元信息 |
| citations | string[] | 引用的设定/事实ID列表 |
| version | number | 版本号 |
| status | string | 状态 |
| createdAt | string | 创建时间 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ChapterSpecNotFoundError | 章节规格不存在 | 返回404错误 |
| ContentGenerationError | 内容生成失败 | 返回500错误，支持重试 |
| WordCountOutOfRange | 字数超出范围 | 返回400错误 |
| RetrievalError | RAG检索失败 | 回退到默认设定 |

**请求示例**：
```json
{
  "projectId": "proj-123",
  "chapterSpec": {
    "id": "spec-456",
    "chapterNumber": 100,
    "title": "突破筑基",
    "plotGoals": ["主角突破境界"],
    "mainConflict": "主角与心魔的斗争",
    "contentRequirements": {
      "wordCount": {"target": 3000, "min": 2700, "max": 3300},
      "keyEvents": [],
      "sceneLocations": [],
      "involvedCharacters": []
    },
    "foreshadowingInstructions": [],
    "constraints": {
      "tone": "紧张刺激",
      "pacing": "normal"
    }
  },
  "previousSummaries": [
    "第九十九章主角进入炼心塔准备突破"
  ],
  "retrievalOptions": {
    "topK": 10,
    "minRelevanceScore": 0.7
  }
}
```

**响应示例**：
```json
{
  "id": "ch-789",
  "projectId": "proj-123",
  "chapterNumber": 100,
  "title": "突破筑基",
  "content": "炼心塔内，灵气缭绕...\n\n（约3000字正文）",
  "metadata": {
    "emotions": ["紧张", "期待", "恐惧"],
    "conflicts": ["内心挣扎", "突破瓶颈"],
    "foreshadowing": {
      "plant": ["神秘血玉光芒"],
      "resolve": []
    },
    "wordCount": 2987,
    "generationTime": 4500
  },
  "citations": [
    "setting-001",
    "fact-123",
    "character-001"
  ],
  "version": 1,
  "status": "draft",
  "createdAt": "2025-01-15T10:35:00Z"
}
```

---

#### GET /api/chapter/{projectId}/chapter/{chapterNumber}

获取指定章节的内容。

```typescript
async getChapter(params: GetChapterRequest): Promise<ChapterContent> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID（路径参数） |
| chapterNumber | number | 是 | 章节号（路径参数） |
| version | number | 否 | 版本号（默认最新） |

**响应字段**：同 generateChapter

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ChapterNotFoundError | 章节不存在 | 返回404错误 |

---

#### PUT /api/chapter/{chapterId}

更新章节内容。

```typescript
async updateChapter(params: UpdateChapterRequest): Promise<ChapterContent> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| chapterId | string | 是 | 章节ID（路径参数） |
| content | string | 否 | 新正文内容 |
| title | string | 否 | 新标题 |
| metadata | ChapterMetadata | 否 | 新元信息 |
| editorId | string | 否 | 人工编辑者ID |
| editorRole | string | 否 | 编辑者角色（author/editor/admin） |
| reason | string | 否 | 修改原因 |
| patchSummary | string | 否 | 修改摘要 |

**响应字段**：同 generateChapter（包含 `editHistory` 更新）

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ChapterNotFoundError | 章节不存在 | 返回404错误 |
| ChapterAlreadyPublished | 已发布章节不允许修改 | 返回400错误 |

---

#### DELETE /api/chapter/{chapterId}

删除章节内容。

```typescript
async deleteChapter(params: DeleteChapterRequest): Promise<SuccessResponse> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| chapterId | string | 是 | 章节ID（路径参数） |
| force | boolean | 否 | 强制删除（包括已发布） |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| success | boolean | 是否成功 |
| message | string | 提示信息 |

---

#### GET /api/chapter/{projectId}/list

列出项目的所有章节。

```typescript
async listChapters(params: ListChaptersRequest): Promise<ChapterList> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID（路径参数） |
| status | string | 否 | 按状态筛选 |
| volumeNumber | number | 否 | 按卷筛选 |
| page | number | 否 | 页码（默认1） |
| pageSize | number | 否 | 每页数量（默认50） |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| chapters | ChapterSummary[] | 章节摘要列表 |
| total | number | 总数 |
| page | number | 当前页 |
| pageSize | number | 每页数量 |

---

#### GET /api/chapter/{chapterId}/metadata

获取章节元信息。

```typescript
async getChapterMetadata(params: GetMetadataRequest): Promise<ChapterMetadata> {
  // 实现代码
}
```

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| emotions | string[] | 情绪标签 |
| conflicts | string[] | 冲突标签 |
| foreshadowing | ForeshadowingMeta | 伏笔元信息 |
| wordCount | number | 实际字数 |
| generationTime | number | 生成耗时(ms) |
| llmModel | string | 使用的LLM模型 |
| llmTokens | TokenUsage | Token使用情况 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| chapter.generated | 章节已生成 | ChapterGeneratedEvent |
| chapter.updated | 章节已更新 | ChapterUpdatedEvent |
| chapter.deleted | 章节已删除 | ChapterDeletedEvent |
| chapter.published | 章节已发布 | ChapterPublishedEvent |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| chapter-spec.updated | 章节规格已更新 | 标记相关章节需重新生成 |
| quality-report.failed | 质量审核失败 | 触发重写流程 |

**事件定义**：

```typescript
interface ChapterGeneratedEvent {
  eventType: 'chapter.generated';
  chapterId: string;
  projectId: string;
  chapterNumber: number;
  wordCount: number;
  metadata: ChapterMetadata;
  timestamp: string;
}

interface ChapterUpdatedEvent {
  eventType: 'chapter.updated';
  chapterId: string;
  projectId: string;
  chapterNumber: number;
  changes: string[];
  timestamp: string;
}

interface ChapterDeletedEvent {
  eventType: 'chapter.deleted';
  chapterId: string;
  projectId: string;
  chapterNumber: number;
  timestamp: string;
}

interface ChapterPublishedEvent {
  eventType: 'chapter.published';
  chapterId: string;
  projectId: string;
  chapterNumber: number;
  timestamp: string;
}
```

---

## 1.3 内部服务接口

### ChapterGenerationService

```typescript
class ChapterGenerationService {
  /**
   * 生成章节正文
   */
  async generateChapter(
    input: ChapterGenerationInput
  ): Promise<ChapterContent>;

  /**
   * 获取章节内容
   */
  async getChapter(
    projectId: string,
    chapterNumber: number,
    version?: number
  ): Promise<ChapterContent>;

  /**
   * 更新章节内容
   */
  async updateChapter(
    chapterId: string,
    updates: Partial<ChapterContent>
  ): Promise<ChapterContent>;

  /**
   * 删除章节
   */
  async deleteChapter(
    chapterId: string,
    force?: boolean
  ): Promise<void>;

  /**
   * 批量生成章节
   */
  async batchGenerateChapters(
    projectId: string,
    chapterSpecs: ChapterSpec[]
  ): Promise<ChapterContent[]>;

  /**
   * 重新生成章节
   */
  async regenerateChapter(
    chapterId: string,
    reason: string
  ): Promise<ChapterContent>;

  /**
   * 导出章节
   */
  async exportChapter(
    chapterId: string,
    format: 'markdown' | 'html' | 'pdf'
  ): Promise<string>;
}
```

---

## 1.4 Python 服务接口

```python
from typing import Dict, List, Optional
from pydantic import BaseModel

class ChapterGenerationInput(BaseModel):
    """章节生成输入"""
    project_id: str
    chapter_spec: Dict
    previous_summaries: List[str] = []
    retrieval_options: Dict = {}

class ChapterMetadata(BaseModel):
    """章节元信息"""
    emotions: List[str]
    conflicts: List[str]
    foreshadowing: Dict[str, List[str]]
    word_count: int
    generation_time: int
    llm_model: str

class ChapterGenerationService:
    """章节生成服务"""

    async def generate_chapter(
        self,
        project_id: str,
        chapter_spec: Dict,
        previous_summaries: Optional[List[str]] = None,
        retrieval_options: Optional[Dict] = None
    ) -> Dict:
        """生成章节正文"""
        pass

    async def get_chapter(
        self,
        project_id: str,
        chapter_number: int,
        version: Optional[int] = None
    ) -> Dict:
        """获取章节内容"""
        pass

    async def regenerate_chapter(
        self,
        chapter_id: str,
        reason: str
    ) -> Dict:
        """重新生成章节"""
        pass

    async def batch_generate_chapters(
        self,
        project_id: str,
        chapter_specs: List[Dict]
    ) -> List[Dict]:
        """批量生成章节"""
        pass
```

---

## 1.5 RAG检索接口

### FactRetrievalService

```typescript
class FactRetrievalService {
  /**
   * 检索相关设定/事实
   */
  async retrieveFacts(
    query: string,
    projectId: string,
    options: RetrievalOptions
  ): Promise<FactRecord[]>;

  /**
   * 构建RAG上下文
   */
  async buildRagContext(
    chapterSpec: ChapterSpec,
    retrievedFacts: FactRecord[]
  ): Promise<string>;
}

interface RetrievalOptions {
  topK?: number;              // 返回结果数量
  minRelevanceScore?: number; // 最低相关度分数
  categories?: string[];      // 检索类别
  excludeIds?: string[];      // 排除的ID
}
```

---

## 1.6 调用示例

### Python 客户端

```python
from chapter_generation_client import ChapterGenerationClient

client = ChapterGenerationClient(api_url="http://localhost:8000")

# 生成章节
chapter = await client.generate_chapter(
    project_id="proj-123",
    chapter_spec=chapter_spec,
    previous_summaries=["前一章摘要"],
    retrieval_options={"topK": 10}
)

print(f"生成章节: {chapter['title']}")
print(f"字数: {chapter['metadata']['wordCount']}")
print(f"引用: {', '.join(chapter['citations'])}")
```

### TypeScript 客户端

```typescript
import { ChapterGenerationClient } from '@ai-novel/chapter-generation';

const client = new ChapterGenerationClient({
  baseUrl: 'http://localhost:8000'
});

// 生成章节
const chapter = await client.generateChapter({
  projectId: 'proj-123',
  chapterSpec,
  previousSummaries: ['前一章摘要'],
  retrievalOptions: { topK: 10 }
});

console.log(`生成章节: ${chapter.title}`);
console.log(`字数: ${chapter.metadata.wordCount}`);
console.log(`引用: ${chapter.citations.join(', ')}`);
```

### cURL 示例

```bash
# 生成章节
curl -X POST http://localhost:8000/api/chapter/generate \
  -H "Content-Type: application/json" \
  -d '{
    "projectId": "proj-123",
    "chapterSpec": {},
    "previousSummaries": []
  }'

# 获取章节
curl http://localhost:8000/api/chapter/proj-123/chapter/100

# 更新章节
curl -X PUT http://localhost:8000/api/chapter/ch-789 \
  -H "Content-Type: application/json" \
  -d '{
    "title": "新标题",
    "content": "更新后的内容"
  }'

# 删除章节
curl -X DELETE http://localhost:8000/api/chapter/ch-789

# 列出章节
curl http://localhost:8000/api/chapter/proj-123/list

# 获取章节元信息
curl http://localhost:8000/api/chapter/ch-789/metadata
```

---

## 1.7 性能指标

| 操作 | 目标响应时间 | P95 | P99 |
|------|-------------|-----|-----|
| generateChapter | < 30s | < 45s | < 60s |
| getChapter | < 200ms | < 500ms | < 1s |
| updateChapter | < 500ms | < 1s | < 2s |
| listChapters | < 500ms | < 1s | < 2s |

---

## 1.8 限流策略

| 接口 | 限流规则 |
|------|---------|
| POST /api/chapter/generate | 5 req/min per project |
| GET /api/chapter/{projectId}/chapter/{chapterNumber} | 100 req/min per project |
| PUT /api/chapter/{chapterId} | 20 req/min per project |
| DELETE /api/chapter/{chapterId} | 10 req/min per project |

---

## 1.9 错误码定义

| 错误码 | 描述 | HTTP状态码 |
|--------|------|-----------|
| CHAPTER_NOT_FOUND | 章节不存在 | 404 |
| CHAPTER_SPEC_NOT_FOUND | 章节规格不存在 | 404 |
| CONTENT_GENERATION_FAILED | 内容生成失败 | 500 |
| WORD_COUNT_OUT_OF_RANGE | 字数超出范围 | 400 |
| CHAPTER_ALREADY_PUBLISHED | 章节已发布 | 400 |
| RETRIEVAL_FAILED | RAG检索失败 | 500 |
| RATE_LIMIT_EXCEEDED | 超出限流 | 429 |
