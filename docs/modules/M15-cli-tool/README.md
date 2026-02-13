# M15 - CLI 工具

## 模块定位
为开发者与运维提供命令行入口，支持单模块执行、任务查询、日志查看、队列操作、重试/取消、指标与导出能力。

## 适用场景
- 开发调试：快速触发单模块、查看输出
- 运维排障：检查任务状态与日志
- 质量运营：导出质量报告、查看系统指标

## 快速示例
```bash
# 列出模块
cli modules list

# 运行单模块
cli run --module M02 --input input.json --project-id proj-001

# 查询任务状态
cli status --task-id task-123
```

## 依赖
- API Gateway（默认）
- 编排引擎（任务队列/状态存储）

## 相关文档
- [API 设计](./api.md)
- [数据模型](./data-model.md)
- [测试计划](./tests.md)
- [评测定义](../../SRS/07-Evaluation-Definition.md)
