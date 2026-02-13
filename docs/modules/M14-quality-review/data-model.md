# 数据模型

## QualityReport

```typescript
interface QualityReport {
  id: string;
  chapterId: string;
  chapterNumber: number;
  
  // 评分详情
  scores: {
    plot: {          // 剧情推进
      score: number;
      weight: number;
      checks: {
        has_progress: boolean;
        has_conflict: boolean;
        follows_outline: boolean;
      };
      details: string;
    };
    character: {      // 人物塑造
      score: number;
      weight: number;
      checks: {
        consistent_behavior: boolean;
      };
      details: string;
    };
    writing: {       // 文笔流畅
      score: number;
      weight: number;
      checks: {
        fluent: boolean;
      };
      details: string;
    };
    foreshadowing: {  // 伏笔处理
      score: number;
      weight: number;
      checks: {
        follows_plan: boolean;
      };
      details: string;
    };
    pacing: {        // 节奏控制
      score: number;
      weight: number;
      checks: {
        word_count_ok: boolean;
      };
      details: string;
    };
  };
  
  // 总分
  totalScore: number;
  
  // 一致性检查结果
  consistencyCheck: {
    totalFacts: number;              // 新增事实总数
    conflicts: Conflict[];            // 冲突列表
    conflictRate: number;            // 冲突率
    hasCriticalConflict: boolean;    // 是否有致命冲突
  };
  
  // 重写建议
  rewriteSuggestions: RewriteSuggestion[];
  
  // 决策
  decision: 'approve' | 'rewrite' | 'manual_review';
  rewriteCount?: number;
  
  // 元信息
  model: string;
  duration: number;               // 审核耗时(ms)
  createdAt: string;
}

interface Conflict {
  id: string;
  rule: string;                    // 冲突规则ID（CR-XXX）
  severity: 'critical' | 'major' | 'minor';
  description: string;
  factId?: string;                // 冲突的事实ID
  suggestedFix?: string;
}

interface RewriteSuggestion {
  category: string;
  issue: string;
  suggestion: string;
  priority: 'high' | 'medium' | 'low';
}
```

---

## ChapterVersion

```typescript
interface ChapterVersion {
  id: string;
  chapterId: string;
  version: number;
  content: string;
  qualityReport: QualityReport;
  createdAt: string;
}
```

---

## ReaderFeedback

```typescript
interface ReaderFeedback {
  id: string;
  projectId: string;
  chapterId: string;
  chapterNumber: number;
  score: number;                  // 0-10
  tags?: string[];                // 反馈标签
  comment?: string;
  source?: 'internal' | 'platform';
  createdAt: string;
}
```

---

## SystemMetrics

```typescript
interface SystemMetrics {
  uptimeSec: number;
  generation: {
    p50Ms: number;
    p95Ms: number;
    successRate: number;
  };
  review: {
    p50Ms: number;
    p95Ms: number;
    successRate: number;
  };
  cost: {
    avgPerChapter: number;
    dailyTotal: number;
  };
  queueDepth: number;
  updatedAt: string;
}
```

---

## ExportJob

```typescript
interface ExportJob {
  id: string;
  projectId: string;
  format: 'csv' | 'json';
  range: { startChapter: number; endChapter: number };
  status: 'pending' | 'running' | 'completed' | 'failed';
  downloadUrl?: string;
  createdAt: string;
}
```
