# API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateArtifacts | 生成功法/法宝体系 | ArtifactInput | ArtifactSystem |
| getArtifacts | 获取功法/法宝体系 | projectId | ArtifactSystem |
| updateArtifacts | 更新功法/法宝体系 | ArtifactPatch | ArtifactSystem |

### 详细定义

#### generateArtifacts

```typescript
async generateArtifacts(params: ArtifactInput): Promise<ArtifactSystem> {
  // 生成功法分类、法宝系统、炼制系统、成长路径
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
| techniqueClassification | TechniqueClassification | 功法分类 |
| artifactSystem | ArtifactSystemDefinition | 法宝系统 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ArtifactDesignError | 设计失败 | 重试或降级模板 |
| ValidationError | 校验失败 | 返回错误 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| artifacts.generated | 体系生成完成 | ArtifactSystem |
| artifacts.updated | 体系更新完成 | ArtifactSystem |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| cultivation_system.generated | 修炼体系生成 | 触发功法/法宝生成 |

---

## 1.3 调用示例

```typescript
const engine = new ArtifactSystemEngine();
const result = await engine.generateArtifacts({ projectId, worldRules, cultivationSystem });
```
