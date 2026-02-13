# 数据模型

## CliRunRequest

```typescript
interface CliRunRequest {
  moduleId: string;
  projectId: string;
  inputPath: string;
  dryRun?: boolean;
}
```

## CliRunResult

```typescript
interface CliRunResult {
  taskId: string;
  moduleId: string;
  status: 'queued' | 'running' | 'succeeded' | 'failed';
  submittedAt: string;
}
```

## CliTaskStatus

```typescript
interface CliTaskStatus {
  taskId: string;
  status: 'queued' | 'running' | 'succeeded' | 'failed' | 'canceled';
  progress?: number;
  startedAt?: string;
  updatedAt: string;
  error?: string;
}
```

## CliLogEvent

```typescript
interface CliLogEvent {
  ts: string;
  level: 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';
  message: string;
}
```

## CliMetricSnapshot

```typescript
interface CliMetricSnapshot {
  generationP95Ms: number;
  reviewP95Ms: number;
  successRate: number;
  avgCostPerChapter: number;
  queueDepth: number;
  updatedAt: string;
}
```

## CliExportRequest

```typescript
interface CliExportRequest {
  projectId: string;
  type: 'quality' | 'outline';
  format: 'csv' | 'json';
  range?: { startChapter: number; endChapter: number };
}
```
