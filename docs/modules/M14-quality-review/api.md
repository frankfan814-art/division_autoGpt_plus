# M14 - 质量审核与迭代修正系统 - API 设计

## 1.1 公开接口

### REST API

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| reviewChapter | 审核章节质量 | ReviewRequest | QualityReport |
| rewriteChapter | 根据报告重写章节 | RewriteRequest | ChapterContent |
| getReport | 获取质量报告 | GetReportRequest | QualityReport |
| getChapterVersions | 获取章节版本历史 | GetVersionsRequest | ChapterVersions |
| approveReport | 人工批准报告 | ApproveRequest | QualityReport |
| exportReports | 导出质量报告 | ExportRequest | ExportJob |
| getSystemMetrics | 获取系统健康与性能指标 | MetricsRequest | SystemMetrics |
| submitReaderFeedback | 提交读者评分与反馈 | FeedbackRequest | ReaderFeedback |

### 详细定义

#### POST /api/quality/review

执行质量审核。

```typescript
async reviewChapter(params: ReviewRequest): Promise<QualityReport> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| chapterId | string | 是 | 章节ID |
| chapterContent | ChapterContent | 是 | 章节内容 |
| chapterSpec | ChapterSpec | 是 | 章节规格 |
| factStore | FactStore | 是 | 事实库 |
| options | ReviewOptions | 否 | 审核选项 |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 报告ID |
| chapterId | string | 章节ID |
| chapterNumber | number | 章节号 |
| scores | ScoreBreakdown | 评分详情 |
| totalScore | number | 总分 (0-100) |
| consistencyCheck | ConsistencyCheckResult | 一致性检查结果 |
| rewriteSuggestions | RewriteSuggestion[] | 重写建议 |
| decision | string | 决策（approve/rewrite/manual_review） |
| rewriteCount | number | 重写次数 |
| model | string | 审核模型 |
| duration | number | 审核耗时(ms) |
| createdAt | string | 创建时间 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ChapterNotFoundError | 章节不存在 | 返回404错误 |
| FactStoreNotFoundError | 事实库不存在 | 返回404错误 |
| ReviewModelError | 审核模型错误 | 返回500错误，支持重试 |

**请求示例**：
```json
{
  "chapterId": "ch-789",
  "chapterContent": {
    "id": "ch-789",
    "content": "炼心塔内，灵气缭绕...",
    "metadata": {}
  },
  "chapterSpec": {
    "id": "spec-456",
    "chapterNumber": 100,
    "plotGoals": ["主角突破境界"],
    "mainConflict": "主角与心魔的斗争"
  },
  "factStore": {
    "facts": []
  }
}
```

**响应示例**：
```json
{
  "id": "qr-001",
  "chapterId": "ch-789",
  "chapterNumber": 100,
  "scores": {
    "plot": {
      "score": 25,
      "weight": 0.3,
      "checks": {
        "has_progress": true,
        "has_conflict": true,
        "follows_outline": true
      },
      "details": "剧情有明确进展，冲突设置合理"
    },
    "character": {
      "score": 20,
      "weight": 0.25,
      "checks": {
        "consistent_behavior": true
      },
      "details": "角色行为符合人设"
    },
    "writing": {
      "score": 16,
      "weight": 0.2,
      "checks": {
        "fluent": true
      },
      "details": "文笔流畅，描写生动"
    },
    "foreshadowing": {
      "score": 12,
      "weight": 0.15,
      "checks": {
        "follows_plan": true
      },
      "details": "伏笔处理符合计划"
    },
    "pacing": {
      "score": 8,
      "weight": 0.1,
      "checks": {
        "word_count_ok": true
      },
      "details": "字数符合要求，节奏合理"
    }
  },
  "totalScore": 81,
  "consistencyCheck": {
    "totalFacts": 5,
    "conflicts": [],
    "conflictRate": 0,
    "hasCriticalConflict": false
  },
  "rewriteSuggestions": [],
  "decision": "approve",
  "model": "gpt-4o",
  "duration": 8500,
  "createdAt": "2025-01-15T10:40:00Z"
}
```

---

#### POST /api/quality/{reportId}/rewrite

根据报告重写章节。

```typescript
async rewriteChapter(params: RewriteRequest): Promise<ChapterContent> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| reportId | string | 是 | 报告ID（路径参数） |
| suggestions | string[] | 否 | 选择要应用的建议 |
| options | RewriteOptions | 否 | 重写选项 |

**响应字段**：同 ChapterContent

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ReportNotFoundError | 报告不存在 | 返回404错误 |
| MaxRewriteExceededError | 超过最大重写次数 | 返回400错误 |
| RewriteFailedError | 重写失败 | 返回500错误 |

---

#### GET /api/quality/{chapterId}/versions

获取章节的版本历史。

```typescript
async getChapterVersions(params: GetVersionsRequest): Promise<ChapterVersions> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| chapterId | string | 是 | 章节ID（路径参数） |
| limit | number | 否 | 返回版本数量（默认10） |

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| chapterId | string | 章节ID |
| versions | ChapterVersion[] | 版本列表 |
| totalVersions | number | 总版本数 |

---

#### GET /api/quality/report/{reportId}

获取质量报告。

```typescript
async getReport(params: GetReportRequest): Promise<QualityReport> {
  // 实现代码
}
```

**响应字段**：同 reviewChapter

---

#### PUT /api/quality/report/{reportId}/approve

人工批准报告（覆盖系统决策）。

```typescript
async approveReport(params: ApproveRequest): Promise<QualityReport> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| reportId | string | 是 | 报告ID（路径参数） |
| reason | string | 是 | 批准原因 |
| reviewer | string | 是 | 审核人 |

**响应字段**：同 QualityReport，decision 更新为 "approve"

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| quality.review.completed | 质量审核完成 | ReviewCompletedEvent |
| quality.review.failed | 质量审核失败 | ReviewFailedEvent |
| quality.chapter.approved | 章节已批准 | ChapterApprovedEvent |
| quality.chapter.rewrite | 章节需要重写 | ChapterRewriteEvent |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| chapter.generated | 章节已生成 | 自动触发质量审核 |
| chapter.updated | 章节已更新 | 触发新的质量审核 |

**事件定义**：

```typescript
interface ReviewCompletedEvent {
  eventType: 'quality.review.completed';
  reportId: string;
  chapterId: string;
  totalScore: number;
  decision: string;
  timestamp: string;
}

interface ChapterRewriteEvent {
  eventType: 'quality.chapter.rewrite';
  chapterId: string;
  reportId: string;
  reason: string;
  suggestions: RewriteSuggestion[];
  timestamp: string;
}
```

---

## 1.3 内部服务接口

### QualityReviewService

```typescript
class QualityReviewService {
  /**
   * 审核章节
   */
  async reviewChapter(
    chapterContent: ChapterContent,
    chapterSpec: ChapterSpec,
    factStore: FactStore,
    options?: ReviewOptions
  ): Promise<QualityReport>;

  /**
   * 检查一致性
   */
  async checkConsistency(
    chapterContent: ChapterContent,
    factStore: FactStore
  ): Promise<ConsistencyCheckResult>;

  /**
   * 生成重写建议
   */
  async generateSuggestions(
    report: QualityReport
  ): Promise<RewriteSuggestion[]>;

  /**
   * 决定是否重写
   */
  async makeDecision(
    report: QualityReport
  ): Promise<'approve' | 'rewrite' | 'manual_review'>;

  /**
   * 获取章节版本历史
   */
  async getChapterVersions(
    chapterId: string,
    limit?: number
  ): Promise<ChapterVersion[]>;

  /**
   * 人工批准
   */
  async approveReport(
    reportId: string,
    reason: string,
    reviewer: string
  ): Promise<QualityReport>;
}
```

---

## 1.4 Python 服务接口

```python
from typing import Dict, List, Optional
from pydantic import BaseModel

class QualityReviewService:
    """质量审核服务"""

    async def review_chapter(
        self,
        chapter_content: Dict,
        chapter_spec: Dict,
        fact_store: Dict,
        options: Optional[Dict] = None
    ) -> Dict:
        """审核章节"""
        pass

    async def check_consistency(
        self,
        chapter_content: Dict,
        fact_store: Dict
    ) -> Dict:
        """检查一致性"""
        pass

    async def generate_rewrite_suggestions(
        self,
        report: Dict
    ) -> List[Dict]:
        """生成重写建议"""
        pass

    async def make_decision(
        self,
        total_score: int,
        conflict_rate: float,
        has_critical_conflict: bool
    ) -> str:
        """决定是否重写"""
        pass

    async def approve_manually(
        self,
        report_id: str,
        reason: str,
        reviewer: str
    ) -> Dict:
        """人工批准"""
        pass
```

---

## 1.5 评分标准

### 评分维度

| 维度 | 权重 | 检查项 | 最低分 | 满分 |
|------|------|--------|--------|------|
| 剧情推进 | 30% | 有进展、有冲突、符合大纲 | 18 | 30 |
| 人物塑造 | 25% | 行为符合人设、有发展 | 15 | 25 |
| 文笔流畅 | 20% | 语句通顺、描写生动 | 12 | 20 |
| 伏笔处理 | 15% | 埋设/回收符合计划 | 9 | 15 |
| 节奏控制 | 10% | 字数达标、节奏合理 | 6 | 10 |

### 通过条件

- 总分 ≥ 75/100
- 各维度最低分满足
- 一致性冲突率 ≤ 1%
- 无 critical 冲突

---

## 1.6 一致性检查规则

### 冲突类型

| 规则ID | 类型 | 严重程度 | 描述 |
|--------|------|----------|------|
| CR-001 | 设定冲突 | critical | 与世界观设定冲突 |
| CR-002 | 角色状态冲突 | critical | 角色状态前后矛盾 |
| CR-003 | 时间线冲突 | critical | 时间顺序错误 |
| MJ-001 | 逻辑冲突 | major | 逻辑不合理 |
| MJ-002 | 描述冲突 | major | 描述前后不一致 |
| MN-001 | 细节冲突 | minor | 小细节不一致 |

### 冲突检测

```typescript
interface ConflictDetectionRule {
  id: string;
  type: 'critical' | 'major' | 'minor';
  description: string;
  check: (content: string, factStore: FactStore) => Conflict[];
}

const CONFLICT_RULES: ConflictDetectionRule[] = [
  {
    id: 'CR-001',
    type: 'critical',
    description: '设定冲突检测',
    check: (content, factStore) => {
      // 检测实现
    }
  },
  // ... 更多规则
];
```

---

## 1.7 调用示例

### Python 客户端

```python
from quality_review_client import QualityReviewClient

client = QualityReviewClient(api_url="http://localhost:8000")

# 审核章节
report = await client.review_chapter(
    chapter_id="ch-789",
    chapter_content=chapter_content,
    chapter_spec=chapter_spec,
    fact_store=fact_store
)

print(f"总分: {report['totalScore']}")
print(f"决策: {report['decision']}")

# 获取版本历史
versions = await client.get_chapter_versions(
    chapter_id="ch-789",
    limit=5
)
```

### TypeScript 客户端

```typescript
import { QualityReviewClient } from '@ai-novel/quality-review';

const client = new QualityReviewClient({
  baseUrl: 'http://localhost:8000'
});

// 审核章节
const report = await client.reviewChapter({
  chapterId: 'ch-789',
  chapterContent,
  chapterSpec,
  factStore
});

console.log(`总分: ${report.totalScore}`);
console.log(`决策: ${report.decision}`);
```

### cURL 示例

```bash
# 审核章节
curl -X POST http://localhost:8000/api/quality/review \
  -H "Content-Type: application/json" \
  -d '{
    "chapterId": "ch-789",
    "chapterContent": {},
    "chapterSpec": {},
    "factStore": {}
  }'

# 获取报告
curl http://localhost:8000/api/quality/report/qr-001

# 获取版本历史
curl http://localhost:8000/api/quality/ch-789/versions

# 人工批准
curl -X PUT http://localhost:8000/api/quality/report/qr-001/approve \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "质量符合要求",
    "reviewer": "admin"
  }'
```

---

## 1.7 扩展接口

#### POST /api/quality/export

导出质量报告。

```typescript
async exportReports(params: ExportRequest): Promise<ExportJob> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| format | string | 是 | 导出格式（csv/json） |
| range | object | 是 | 章节范围 |

**响应字段**：`ExportJob`

---

#### GET /api/quality/metrics

获取系统健康与性能指标。

```typescript
async getSystemMetrics(params: MetricsRequest): Promise<SystemMetrics> {
  // 实现代码
}
```

**响应字段**：`SystemMetrics`

---

#### POST /api/quality/feedback

提交读者评分与反馈。

```typescript
async submitReaderFeedback(params: FeedbackRequest): Promise<ReaderFeedback> {
  // 实现代码
}
```

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| chapterId | string | 是 | 章节ID |
| score | number | 是 | 评分（0-10） |
| comment | string | 否 | 反馈内容 |
| tags | string[] | 否 | 标签 |

---

## 1.8 性能指标

| 操作 | 目标响应时间 | P95 | P99 |
|------|-------------|-----|-----|
| reviewChapter | < 30s | < 45s | < 60s |
| checkConsistency | < 10s | < 15s | < 20s |
| getReport | < 100ms | < 200ms | < 500ms |
| getChapterVersions | < 200ms | < 400ms | < 1s |

---

## 1.9 限流策略

| 接口 | 限流规则 |
|------|---------|
| POST /api/quality/review | 10 req/min per project |
| POST /api/quality/{reportId}/rewrite | 5 req/min per project |
| GET /api/quality/report/{reportId} | 100 req/min per project |
| POST /api/quality/export | 5 req/min per project |
| GET /api/quality/metrics | 60 req/min per project |
| POST /api/quality/feedback | 30 req/min per project |

---

## 1.10 错误码定义

| 错误码 | 描述 | HTTP状态码 |
|--------|------|-----------|
| CHAPTER_NOT_FOUND | 章节不存在 | 404 |
| FACT_STORE_NOT_FOUND | 事实库不存在 | 404 |
| REPORT_NOT_FOUND | 报告不存在 | 404 |
| MAX_REWRITE_EXCEEDED | 超过最大重写次数 | 400 |
| REVIEW_MODEL_ERROR | 审核模型错误 | 500 |
| RATE_LIMIT_EXCEEDED | 超出限流 | 429 |
| EXPORT_FAILED | 导出失败 | 500 |
| FEEDBACK_INVALID | 反馈参数错误 | 400 |
