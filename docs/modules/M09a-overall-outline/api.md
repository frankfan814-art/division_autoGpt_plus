# API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateOverallOutline | 生成整体大纲 | OutlineInput | OverallOutline |
| updateOutline | 根据设定变更更新大纲 | OutlineUpdateInput | OverallOutline |
| getOutline | 获取大纲 | projectId | OverallOutline |
| createStageSnapshot | 创建阶段节点快照 | StageSnapshotInput | OutlineSnapshot |

### 详细定义

#### generateOverallOutline

```typescript
async generateOverallOutline(params: OutlineInput): Promise<OverallOutline> {
  // 实现
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| storyCore | StoryCore | 是 | 故事母题与核心冲突 |
| masterTimeline | MasterTimeline | 是 | 主线时间轴 |
| volumePlan | VolumePlan | 是 | 分卷结构 |

**返回值说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| overallOutline | OverallOutline | 生成的大纲 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| OutlineInputError | 输入缺失 | 返回错误并记录 |
| TimelineGapError | 时间轴不完整 | 返回警告并请求补全 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| outline.generated | 大纲生成完成 | OverallOutline |
| outline.updated | 大纲更新完成 | OverallOutline |
| outline.snapshot.created | 快照创建完成 | OutlineSnapshot |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| timeline.updated | 时间轴更新 | 触发局部重算 |
| volume.updated | 分卷更新 | 触发分卷大纲重算 |

---

## 1.3 调用示例

```typescript
const result = await engine.generateOverallOutline({
  projectId,
  storyCore,
  masterTimeline,
  volumePlan
});
```
