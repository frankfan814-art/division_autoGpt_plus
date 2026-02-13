# M15 - CLI 工具 - 概览

## 1. 模块目标
提供统一的命令行能力，用于单模块执行与运维管理，确保开发与运维能在无需 UI 的情况下完成调试、监控与导出。

## 2. 核心能力
- 模块发现与执行：`modules list` / `run`
- 任务追踪：`status` / `logs`
- 运维控制：`queue` / `retry` / `cancel`
- 指标与导出：`metrics` / `export`

## 3. 与系统关系
- CLI 通过 API Gateway 调用编排引擎
- 任务模型与 M14 审核任务一致（状态、日志、耗时）

## 4. 运行流程
```mermaid
flowchart LR
  A[CLI命令] --> B[API Gateway]
  B --> C[编排引擎]
  C --> D[模块执行]
  C --> E[任务状态/日志]
  D --> E
  E --> F[CLI输出]
```

## 5. 关键约束
- CLI 只负责触发与查询，不负责权限系统实现
- 默认输出 JSON，支持 `--format table`
- 所有命令需返回标准退出码
