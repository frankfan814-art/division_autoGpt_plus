# API 接口

## 模块 API

### POST /api/world-rules/generate

生成世界观规则设定。

**请求**：
```json
{
  "projectId": "string",
  "input": {}
}
```

**响应**：
```json
{
  "id": "string",
  "data": {},
  "version": 1
}
```

---

### GET /api/world-rules/{projectId}

获取项目的世界观规则设定。

**响应**：
```json
{
  "projectId": "string",
  "data": {}
}
```

---

### PUT /api/world-rules/{id}

更新世界观规则设定。

**请求**：
```json
{
  "data": {}
}
```

---

## 内部服务接口

### generate

```python
async def generate(input_data) -> OutputData:
    """生成设定"""
  # 1. 生成物理/魔法/能量/时空/生命/因果规则
  # 2. 执行一致性校验
  # 3. 持久化并返回
  ...
```

### validate

```python
async def validate(data) -> ValidationResult:
    """验证设定"""
  # 1. 检查规则内部一致性
  # 2. 检查与故事核心冲突
  # 3. 返回验证结果
  ...
```
