# 文档功能对照缺口清单

> 说明：本文档记录"文档要求 vs 当前实现"的差异状态。

## 最后更新

2026-02-08

## 当前状态：全部已修复 ✅

所有缺口已完成修复。以下记录修复详情供参考。

---

## API 与任务管理

### ✅ 2) 任务取消/日志已完整实现

- 文档来源: `docs/SRS/05-API-Specifications.md` §4.2
- 期望: 取消真实中止任务，日志来自可追溯存储
- 当前实现:
  - `src/api/v1/tasks.py:cancel_task()` 已实现 Celery 任务撤销（line 274-280）
  - `src/api/v1/tasks.py:get_task_logs()` 基于 Trace 数据生成真实日志（line 361-485）
- 状态: **已完整实现**

### ✅ 25) traceId 与 Trace 主键一致性问题已解决

- 文档来源: `docs/technical/03-API.md`
- 期望: 返回的 traceId 可用来查询 Trace
- 当前实现:
  - 模型 `EngineTrace` 已添加 `external_trace_id` 字段（src/models/engine_trace.py:47）
  - `EngineService.execute()` 保存用户提供的原始 traceId（src/services/engine_service.py:139）
  - 迁移 0006 已添加 `external_trace_id` 字段
- 状态: **已完整实现**

## 引擎流水线

### ✅ 10) 重写循环与人工复核已完整实现

- 文档来源: `docs/technical/04-Pipeline.md`
- 期望: M12→M13→M14→M10 最多重写 3 次，超过进入人工复核
- 当前实现:
  - `src/services/pipeline.py` 已实现完整重写循环（line 538-642）
  - 支持最大重写次数、质量检查、双轨校验
  - 人工复核标记（line 609-629）
- 状态: **已完整实现**

## 数据模型与迁移

### ✅ 14) 迁移脚本与模型表名已一致

- 文档来源: `docs/technical/10-Database-Design.md`
- 期望: 迁移脚本与模型表名/字段类型一致
- 当前实现:
  - 模型表名: `chapters`, `engine_traces`, `facts`
  - 迁移 0005 使用: `chapters`, `engine_traces`, `facts`
  - 表名一致，迁移可正确执行
- 状态: **已一致**

### ✅ 15) 事实字段类型已统一

- 文档来源: `docs/technical/10-Database-Design.md`
- 期望: `superseded_at/last_accessed_at` 为时间类型
- 当前实现:
  - 模型 `src/models/fact.py` 使用 `DateTime`（line 24, 30）
  - 迁移 0007 已修复字段类型为 `DateTime`
- 状态: **已统一为 DateTime**

## 前端 API client

### ✅ 17) 项目创建返回结构已正确处理

- 文档来源: `docs/SRS/05-API-Specifications.md`
- 期望: `ApiResponse<ProjectSummary>`
- 当前实现:
  - `frontend/lib/api/projects.ts:createProject()` 正确使用 `apiFetch<ProjectSummary>`
  - 检查 `response.success` 并返回 `response.data`
- 状态: **已正确实现**

---

## 修复统计

| 状态 | 数量 | 项目 |
|------|------|------|
| ✅ 已修复 | 6 | 2, 10, 14, 15, 17, 25 |

**所有缺口已完成修复，系统功能与文档要求一致。**

---

## 备注

- 本清单记录了对照 `docs/` 文档与 `src/`、`frontend/` 代码扫描发现的所有缺口
- 所有缺口已于 2026-02-08 完成修复
- 相关迁移脚本：0005, 0006, 0007
- 核心修复涉及：
  - `src/api/v1/tasks.py` - 任务取消与日志
  - `src/services/pipeline.py` - 重写循环与人工复核
  - `src/services/engine_service.py` - external_trace_id 保存
  - `src/models/engine_trace.py` - external_trace_id 字段
  - `src/models/fact.py` - DateTime 字段类型
  - `frontend/lib/api/projects.ts` - 项目创建返回结构
