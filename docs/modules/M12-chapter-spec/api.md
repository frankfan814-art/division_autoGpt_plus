# M12 - 章节规格生成器 - API 设计

## 1.1 公开接口

### REST API

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateChapterSpec | 生成章节规格 | ChapterSpecInput | ChapterSpec |
| getChapterSpec | 获取章节规格 | GetSpecRequest | ChapterSpec |
| updateChapterSpec | 更新章节规格 | UpdateSpecRequest | ChapterSpec |
| deleteChapterSpec | 删除章节规格 | DeleteSpecRequest | SuccessResponse |
| listChapterSpecs | 列出章节规格 | ListSpecsRequest | ChapterSpecList |

### 详细定义

#### POST /api/chapter-spec/generate

生成章节规格。

```typescript
async generateChapterSpec(params: ChapterSpecInput): Promise<ChapterSpec> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| chapterNumber | number | 是 | 章节号 |
| volumePlan | VolumePlan | 是 | 分卷计划 |
| masterTimeline | MasterTimeline | 是 | 主时间轴 |
| foreshadowingPlan | ForeshadowingPlan | 是 | 伏笔计划 |
| characterStates | Record<string, CharacterState> | 是 | 角色状态 |
| previousChapter | Chapter | 否 | 上一章内容 |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 规格ID |
| projectId | string | 项目ID |
| chapterNumber | number | 章节号 |
| title | string | 章节标题 |
| plotGoals | string[] | 剧情目标列表 |
| mainConflict | string | 主要冲突 |
| expectedOutcome | string | 预期结果 |
| contentRequirements | ContentRequirements | 内容要求 |
| foreshadowingInstructions | ForeshadowingInstruction[] | 伏笔指令 |
| constraints | Constraints | 创作约束 |
| metadata | Metadata | 元信息 |
| version | number | 版本号 |
| status | string | 状态 |
| createdAt | string | 创建时间 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ChapterSpecValidationError | 输入参数验证失败 | 返回400错误和详细错误信息 |
| VolumePlanNotFoundError | 分卷计划不存在 | 返回404错误 |
| TimelineNotFoundError | 主时间轴不存在 | 返回404错误 |
| LLMGenerationError | LLM生成失败 | 返回500错误，支持重试 |

**请求示例**：
```json
{
  "projectId": "proj-123",
  "chapterNumber": 100,
  "volumePlan": {
    "volumeNumber": 1,
    "title": "第一卷：初入仙途",
    "chapters": [100, 101, 102, 103, 104, 105]
  },
  "masterTimeline": {
    "currentPhase": "introduction",
    "events": []
  },
  "foreshadowingPlan": {
    "activeForeshadowing": []
  },
  "characterStates": {
    "char-001": {
      "id": "char-001",
      "name": "张三",
      "state": "alive"
    }
  }
}
```

**响应示例**：
```json
{
  "id": "spec-456",
  "projectId": "proj-123",
  "chapterNumber": 100,
  "title": "突破筑基",
  "plotGoals": ["主角突破境界", "击败对手"],
  "mainConflict": "主角与心魔的斗争",
  "expectedOutcome": "成功突破筑基期",
  "contentRequirements": {
    "wordCount": {
      "target": 3000,
      "min": 2700,
      "max": 3300
    },
    "keyEvents": [
      {"order": 1, "event": "主角进入闭关", "chapterPoint": 0.1},
      {"order": 2, "event": "突破过程", "chapterPoint": 0.5},
      {"order": 3, "event": "成功突破", "chapterPoint": 0.9}
    ],
    "sceneLocations": [
      {"location": "炼心塔", "duration": 0.8}
    ],
    "involvedCharacters": [
      {"characterId": "char-001", "role": "protagonist", "screenTime": 1.0}
    ]
  },
  "foreshadowingInstructions": [
    {
      "foreshadowingId": "fs-001",
      "action": "plant",
      "description": "暗示主角身世",
      "priority": "high"
    }
  ],
  "constraints": {
    "prohibitedItems": [],
    "prohibitedCharacters": [],
    "tone": "紧张刺激",
    "pacing": "normal"
  },
  "metadata": {
    "volumeNumber": 1,
    "chapterInVolume": 1,
    "phase": "introduction",
    "reviewGate": {
      "enabled": true,
      "gateType": "milestone",
      "reason": "第一卷开篇需人工审核",
      "requiredApprovers": 2
    }
  },
  "version": 1,
  "status": "draft",
  "createdAt": "2025-01-15T10:30:00Z"
}
```

---

#### GET /api/chapter-spec/{projectId}/chapter/{chapterNumber}

获取指定章节的规格。

```typescript
async getChapterSpec(params: GetSpecRequest): Promise<ChapterSpec> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID（路径参数） |
| chapterNumber | number | 是 | 章节号（路径参数） |

**响应字段**：同 generateChapterSpec

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| SpecNotFoundError | 章节规格不存在 | 返回404错误 |

---

#### PUT /api/chapter-spec/{specId}

更新章节规格。

```typescript
async updateChapterSpec(params: UpdateSpecRequest): Promise<ChapterSpec> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| specId | string | 是 | 规格ID（路径参数） |
| title | string | 否 | 新标题 |
| plotGoals | string[] | 否 | 新剧情目标 |
| mainConflict | string | 否 | 新主要冲突 |
| contentRequirements | ContentRequirements | 否 | 新内容要求 |
| constraints | Constraints | 否 | 新创作约束 |

**响应字段**：同 generateChapterSpec

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| SpecNotFoundError | 规格不存在 | 返回404错误 |
| SpecAlreadyUsedError | 规格已被使用 | 返回400错误，不允许修改 |

**请求示例**：
```json
{
  "title": "筑基突破（修订版）",
  "plotGoals": ["主角突破境界", "击败对手", "获得法宝"]
}
```

---

#### DELETE /api/chapter-spec/{specId}

删除章节规格。

```typescript
async deleteChapterSpec(params: DeleteSpecRequest): Promise<SuccessResponse> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| specId | string | 是 | 规格ID（路径参数） |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| success | boolean | 是否成功 |
| message | string | 提示信息 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| SpecNotFoundError | 规格不存在 | 返回404错误 |
| SpecAlreadyUsedError | 规格已被使用 | 返回400错误，不允许删除 |

---

#### GET /api/chapter-spec/{projectId}/list

列出项目的所有章节规格。

```typescript
async listChapterSpecs(params: ListSpecsRequest): Promise<ChapterSpecList> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID（路径参数） |
| volumeNumber | number | 否 | 按卷筛选 |
| status | string | 否 | 按状态筛选 |
| page | number | 否 | 页码（默认1） |
| pageSize | number | 否 | 每页数量（默认50） |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| specs | ChapterSpec[] | 章节规格列表 |
| total | number | 总数 |
| page | number | 当前页 |
| pageSize | number | 每页数量 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| chapter-spec.generated | 章节规格已生成 | ChapterSpecGeneratedEvent |
| chapter-spec.updated | 章节规格已更新 | ChapterSpecUpdatedEvent |
| chapter-spec.deleted | 章节规格已删除 | ChapterSpecDeletedEvent |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| volume-plan.updated | 分卷计划已更新 | 更新相关章节规格的元信息 |
| timeline.updated | 主时间轴已更新 | 更新相关章节规格的时间信息 |
| character-state.changed | 角色状态已变更 | 更新相关章节规格的角色信息 |

**事件定义**：

```typescript
interface ChapterSpecGeneratedEvent {
  eventType: 'chapter-spec.generated';
  specId: string;
  projectId: string;
  chapterNumber: number;
  timestamp: string;
}

interface ChapterSpecUpdatedEvent {
  eventType: 'chapter-spec.updated';
  specId: string;
  projectId: string;
  chapterNumber: number;
  changes: string[];
  timestamp: string;
}

interface ChapterSpecDeletedEvent {
  eventType: 'chapter-spec.deleted';
  specId: string;
  projectId: string;
  chapterNumber: number;
  timestamp: string;
}
```

---

## 1.3 内部服务接口

### ChapterSpecService

```typescript
class ChapterSpecService {
  /**
   * 生成章节规格
   */
  async generateChapterSpec(
    input: ChapterSpecInput
  ): Promise<ChapterSpec>;

  /**
   * 获取章节规格
   */
  async getChapterSpec(
    projectId: string,
    chapterNumber: number
  ): Promise<ChapterSpec>;

  /**
   * 更新章节规格
   */
  async updateChapterSpec(
    specId: string,
    updates: Partial<ChapterSpec>
  ): Promise<ChapterSpec>;

  /**
   * 删除章节规格
   */
  async deleteChapterSpec(
    specId: string
  ): Promise<void>;

  /**
   * 批量生成规格
   */
  async batchGenerateSpecs(
    projectId: string,
    chapterNumbers: number[]
  ): Promise<ChapterSpec[]>;

  /**
   * 导出规格
   */
  async exportSpecs(
    projectId: string,
    format: 'json' | 'markdown'
  ): Promise<string>;
}
```

---

## 1.4 Python 服务接口

```python
from typing import Dict, List, Optional
from pydantic import BaseModel

class ChapterSpecInput(BaseModel):
    """章节规格生成输入"""
    project_id: str
    chapter_number: int
    volume_plan: Dict
    master_timeline: Dict
    foreshadowing_plan: Dict
    character_states: Dict[str, Dict]
    previous_chapter: Optional[Dict] = None

class ChapterSpecService:
    """章节规格服务"""

    async def generate_chapter_spec(
        self,
        chapter_number: int,
        volume_plan: Dict,
        master_timeline: Dict,
        foreshadowing_plan: Dict,
        character_states: Dict[str, Dict],
        previous_summary: Optional[str] = None
    ) -> Dict:
        """生成章节规格"""
        pass

    async def get_chapter_spec(
        self,
        project_id: str,
        chapter_number: int
    ) -> Dict:
        """获取章节规格"""
        pass

    async def update_chapter_spec(
        self,
        spec_id: str,
        updates: Dict
    ) -> Dict:
        """更新章节规格"""
        pass

    async def delete_chapter_spec(
        self,
        spec_id: str
    ) -> None:
        """删除章节规格"""
        pass

    async def batch_generate_specs(
        self,
        project_id: str,
        chapter_numbers: List[int]
    ) -> List[Dict]:
        """批量生成规格"""
        pass
```

---

## 1.5 调用示例

### Python 客户端

```python
from chapter_spec_client import ChapterSpecClient

client = ChapterSpecClient(api_url="http://localhost:8000")

# 生成章节规格
spec = await client.generate_spec(
    project_id="proj-123",
    chapter_number=100,
    volume_plan=volume_plan,
    master_timeline=timeline,
    foreshadowing_plan=foreshadowing,
    character_states=character_states
)

print(f"生成规格: {spec['title']}")
print(f"剧情目标: {', '.join(spec['plotGoals'])}")
```

### TypeScript 客户端

```typescript
import { ChapterSpecClient } from '@ai-novel/chapter-spec';

const client = new ChapterSpecClient({
  baseUrl: 'http://localhost:8000'
});

// 生成章节规格
const spec = await client.generateSpec({
  projectId: 'proj-123',
  chapterNumber: 100,
  volumePlan,
  masterTimeline,
  foreshadowingPlan,
  characterStates
});

console.log(`生成规格: ${spec.title}`);
console.log(`剧情目标: ${spec.plotGoals.join(', ')}`);
```

### cURL 示例

```bash
# 生成章节规格
curl -X POST http://localhost:8000/api/chapter-spec/generate \
  -H "Content-Type: application/json" \
  -d '{
    "projectId": "proj-123",
    "chapterNumber": 100,
    "volumePlan": {},
    "masterTimeline": {},
    "foreshadowingPlan": {},
    "characterStates": {}
  }'

# 获取章节规格
curl http://localhost:8000/api/chapter-spec/proj-123/chapter/100

# 更新章节规格
curl -X PUT http://localhost:8000/api/chapter-spec/spec-456 \
  -H "Content-Type: application/json" \
  -d '{
    "title": "新标题",
    "plotGoals": ["目标1", "目标2"]
  }'

# 删除章节规格
curl -X DELETE http://localhost:8000/api/chapter-spec/spec-456

# 列出章节规格
curl http://localhost:8000/api/chapter-spec/proj-123/list
```

---

## 1.6 性能指标

| 操作 | 目标响应时间 | P95 | P99 |
|------|-------------|-----|-----|
| generateChapterSpec | < 5s | < 8s | < 15s |
| getChapterSpec | < 100ms | < 200ms | < 500ms |
| updateChapterSpec | < 200ms | < 400ms | < 1s |
| listChapterSpecs | < 500ms | < 1s | < 2s |

---

## 1.7 限流策略

| 接口 | 限流规则 |
|------|---------|
| POST /api/chapter-spec/generate | 10 req/min per project |
| GET /api/chapter-spec/{projectId}/chapter/{chapterNumber} | 100 req/min per project |
| PUT /api/chapter-spec/{specId} | 20 req/min per project |
| DELETE /api/chapter-spec/{specId} | 10 req/min per project |
