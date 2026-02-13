# API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateFactions | 生成势力系统 | FactionInput | FactionSystem |
| getFactions | 获取势力系统 | projectId | FactionSystem |
| updateFactions | 更新势力系统 | FactionPatch | FactionSystem |

### 详细定义

#### generateFactions

```typescript
async generateFactions(params: FactionInput): Promise<FactionSystem> {
  // 生成势力、关系矩阵、层级与冲突
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| worldRules | object | 是 | 世界规则 |
| cultivationSystem | object | 是 | 修炼体系 |

**返回值说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 系统ID |
| factions | Faction[] | 势力列表 |
| relationships | FactionRelationships | 关系矩阵 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| FactionGenerationError | 生成失败 | 重试或降级模板 |
| BalanceError | 平衡性异常 | 返回校验错误 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| factions.generated | 势力系统生成完成 | FactionSystem |
| factions.updated | 势力系统更新完成 | FactionSystem |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| cultivation_system.generated | 修炼体系生成 | 触发势力生成 |

---

## 1.3 调用示例

```typescript
const engine = new FactionSystemEngine();
const result = await engine.generateFactions({ projectId, worldRules, cultivationSystem });
```
