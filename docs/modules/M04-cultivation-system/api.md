# API 接口

## 模块 API

### POST /api/cultivation-system/generate

生成修炼体系设定。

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

### GET /api/cultivation-system/{projectId}

获取项目的修炼体系设定。

**响应**：
```json
{
  "projectId": "string",
  "data": {}
}
```

---

### PUT /api/cultivation-system/{id}

更新修炼体系设定。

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
  # 1. 生成境界序列与小境界
  # 2. 生成突破条件与节奏表
  # 3. 持久化并返回
  ...
```

### validate

```python
async def validate(data) -> ValidationResult:
    """验证设定"""
  # 1. 校验境界顺序与跨度
  # 2. 校验章节覆盖
  ...
```
