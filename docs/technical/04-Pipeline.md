# 04 章节生成流水线

> 本文描述章节生成的端到端流程（M12 → M13 → M14 → M10），以及并行化与重写循环。

---

## 1. 串行流程（基础闭环）

```
M12 章节规格 → M13 两阶段生成 → M14 双轨校验 → M10 状态回写
```

### 1.1 章节规格（M12）

输入：分卷结构 + 伏笔状态 + 时间线
输出：ChapterSpec（包含场景目标、检索键、需推进伏笔）

### 1.2 章节生成（M13）

- Stage-1：骨架生成（结构化 JSON）
- Stage-2：润色扩写（完整正文）
- 后处理：去重 → 修辞 → 节奏 → 标点

详见 [docs/modules/M13-chapter-generation/implementation.md](docs/modules/M13-chapter-generation/implementation.md)。

### 1.3 质量审核（M14）

- 规则引擎（HardValidator）
- LLM 软校验（ConsistencyChecker）
- 合并为 ConsistencyCheckResult

详见 [docs/modules/M14-quality-review/implementation.md](docs/modules/M14-quality-review/implementation.md)。

### 1.4 状态回写（M10/M11）

- 更新角色状态快照
- 更新伏笔状态（planted → pending / resolved）
- 回写事实库（FactStore）
- **触发 RAG 索引**：
  - 设定类（M01–M07）保存后索引到 L3
  - 事实库更新后索引到 L2
  - 章节生成后索引章节正文到 L3
  - 伏笔更新后索引到 L2

---

## 2. 重写循环

```
生成 → 审核 → 若不通过 → 重写 → 再审核（最多 3 次）
```

当出现以下情况时触发重写：
- 规则引擎产生 critical 冲突
- 质量评分低于阈值
- 一致性冲突率 > 阈值

---

## 3. 并行化流水线（吞吐提升）

```
章节 N   : [M12] → [检索] → [Stage1] → [Stage2] → [M14] → ✅
章节 N+1 :          [M12] → [检索] → [Stage1] → [Stage2] → [M14] → ✅
章节 N+2 :                   [M12] → [检索] → [Stage1] → [Stage2] → ...
```

- pipeline_depth 默认 3
- 保留因果依赖检查（如伏笔必须在上一章确认后推进）

详见 [docs/architecture/Multi-Agent-Architecture.md](docs/architecture/Multi-Agent-Architecture.md) §3.6。

---

## 4. 关键指标

| 指标 | 目标 | 说明 |
|---|---|---|
| 单章生成耗时 | ≤ 30s | Stage1 + Stage2 + 审核 |
| 冲突率 | < 1% | 一致性指标 |
| 重写次数 | ≤ 3 | 超过进入人工复核 |
| 成本 | < $0.5/章 | 两阶段生成优化 |

---

## 5. 失败与降级

- LLM 调用失败 → 重试 / 切换降级模型
- 解析失败 → 人工介入队列
- 规则引擎 critical → 强制重写或人工复核

---

## 7. 指标接口与样例

### 7.1 `/metrics/projects/{project_id}` 字段说明

- `project`：项目进度与规模
- `quality`：质量统计（平均分、通过率、常见问题）
- `engines`：各引擎最新状态摘要
- `rag`：检索指标（请求数/错误/空结果/回退/延迟）

### 7.2 响应样例

```json
{
  "success": true,
  "data": {
    "project": {
      "id": "proj_123",
      "name": "示例项目",
      "status": "writing",
      "target_chapters": 200,
      "target_words_per_chapter": 3000,
      "target_total_words": 600000,
      "actual_chapters": 12,
      "actual_words": 36000,
      "completion_percentage": 6.0
    },
    "quality": {
      "project_id": "proj_123",
      "total_chapters": 12,
      "reviewed_chapters": 10,
      "average_score": 82.5,
      "passed_rate": 80.0,
      "common_issues": [
        {"type": "plot", "count": 3}
      ],
      "improvement_trends": null
    },
    "engines": {
      "project_id": "proj_123",
      "engines": [
        {
          "engine_id": "engine.chapter-generation",
          "status": "success",
          "last_executed": "2026-02-07T10:12:00Z",
          "last_success": true,
          "duration_ms": 5420,
          "total_tokens": 18200
        }
      ],
      "total_engines": 6
    },
    "rag": {
      "project_id": "proj_123",
      "request_count": 120,
      "error_count": 2,
      "empty_count": 8,
      "fallback_count": 12,
      "last_latency_ms": 38.4,
      "avg_latency_ms": 41.7,
      "level_counts": {"l1": 10, "l2": 90, "l3": 20}
    }
  }
}
```

---

## 6. 日志与追踪建议

- traceId 贯穿单章全流程
- 在 Stage1、Stage2、审核、回写写入关键日志
- 记录每章成本与 token 用量
