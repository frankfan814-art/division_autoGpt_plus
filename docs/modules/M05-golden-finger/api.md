# API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateGoldenFinger | 生成金手指系统 | GoldenFingerInput | GoldenFingerSystem |
| getGoldenFinger | 获取金手指系统 | projectId | GoldenFingerSystem |
| updateGoldenFinger | 更新金手指系统 | GoldenFingerPatch | GoldenFingerSystem |

### 详细定义

#### generateGoldenFinger

```typescript
async generateGoldenFinger(params: GoldenFingerInput): Promise<GoldenFingerSystem> {
  // 生成能力、限制、成长与觉醒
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
| id | string | 金手指ID |
| ability | GoldenFingerAbility | 核心能力 |
| progression | GoldenFingerProgression | 成长路径 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| BalanceValidationError | 失衡 | 返回校验错误 |
| AbilityDesignError | 能力生成失败 | 重试或降级模板 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| golden_finger.generated | 金手指生成完成 | GoldenFingerSystem |
| golden_finger.updated | 金手指更新完成 | GoldenFingerSystem |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| cultivation_system.generated | 修炼体系生成 | 触发金手指生成 |

---

## 1.3 调用示例

```typescript
const engine = new GoldenFingerEngine();
const result = await engine.generateGoldenFinger({ projectId, worldRules, cultivationSystem });
```
