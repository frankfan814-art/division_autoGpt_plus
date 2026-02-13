# M15 - CLI 工具 - API 设计

## 1.1 命令列表

| 命令 | 描述 | 输入 | 输出 | 退出码 |
|------|------|------|------|--------|
| `cli modules list` | 列出可用模块 | - | ModuleList | 0/4 |
| `cli run` | 触发单模块执行 | RunOptions | RunResult | 0/2/4/5 |
| `cli status` | 查询任务状态 | TaskId | TaskStatus | 0/3 |
| `cli logs` | 获取任务日志 | TaskId | LogStream | 0/3 |
| `cli queue list` | 列出队列任务 | QueueFilter | QueueList | 0 |
| `cli queue clear` | 清空队列 | QueueScope | Success | 0/4 |
| `cli retry` | 重试任务 | TaskId | TaskStatus | 0/3/4 |
| `cli cancel` | 取消任务 | TaskId | TaskStatus | 0/3/4 |
| `cli metrics` | 获取系统指标 | - | MetricSnapshot | 0 |
| `cli export` | 导出报告 | ExportOptions | ExportJob | 0/2/4 |

## 1.2 退出码约定

| 退出码 | 含义 |
|--------|------|
| 0 | 成功 |
| 2 | 参数错误 |
| 3 | 资源不存在 |
| 4 | 运行失败 |
| 5 | 超时 |

## 1.3 详细定义

### `cli run`

**参数**：
- `--module <id>` 必填
- `--input <file>` 必填（JSON）
- `--project-id <id>` 必填
- `--dry-run` 可选

**输出**：
```json
{
  "taskId": "task-123",
  "moduleId": "M02",
  "status": "queued",
  "submittedAt": "2026-02-06T10:00:00Z"
}
```

### `cli status`

**参数**：
- `--task-id <id>` 必填

**输出**：
```json
{
  "taskId": "task-123",
  "status": "running",
  "progress": 0.6,
  "startedAt": "2026-02-06T10:00:10Z",
  "updatedAt": "2026-02-06T10:00:40Z"
}
```

### `cli logs`

**参数**：
- `--task-id <id>` 必填
- `--tail <n>` 可选

**输出**：
```json
[
  {"ts": "2026-02-06T10:00:12Z", "level": "INFO", "message": "start"}
]
```

### `cli export`

**参数**：
- `--project-id <id>` 必填
- `--type quality|outline` 必填
- `--format csv|json` 必填

**输出**：
```json
{
  "jobId": "exp-001",
  "status": "running",
  "downloadUrl": null
}
```

## 1.4 示例

```bash
cli run --module M02 --input input.json --project-id proj-001
cli status --task-id task-123
cli logs --task-id task-123 --tail 100
cli export --project-id proj-001 --type quality --format csv
```
