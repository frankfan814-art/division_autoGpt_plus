# 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        10个端到端测试
      /------\
     /  集成  \      50个集成测试
    /----------\
   /   单元测试  \   200+个单元测试
  /--------------\
```

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 |
|------|-----------|
| 核心逻辑 | ≥ 90% |
| API接口 | ≥ 80% |
| 数据模型 | 100% |

### 测试用例

#### test_generate_golden_finger

```python
@pytest.mark.asyncio
async def test_generate_golden_finger(golden_finger_engine, sample_input):
    result = await golden_finger_engine.generate(**sample_input)
    assert result.ability
    assert result.progression
```

**测试用例清单**：

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 生成金手指 | P0 | ✅ |
| TC02 | 平衡性校验 | P1 | ⏳ |
| TC03 | 觉醒机制 | P1 | ⏳ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| engine.cultivation-system | 体系输入 | 金手指平衡 |

### 测试用例

#### test_integration_with_cultivation_system

```python
@pytest.mark.asyncio
async def test_integration_with_cultivation_system(golden_finger_engine, cultivation_system):
    result = await golden_finger_engine.generate(project_id="proj-001", world_rules={}, cultivation_system=cultivation_system)
    assert result.ability.essence.name
```

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 生成金手指 | 输入规则+体系→生成→校验 | 产出可用系统 |

### 测试用例

#### test_end_to_end_scenario

```python
@pytest.mark.asyncio
async def test_end_to_end_scenario(golden_finger_engine, sample_input):
    result = await golden_finger_engine.generate(**sample_input)
    assert result.balance
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 响应时间 | < 100ms | 压力测试 |
| 吞吐量 | > 1000 req/s | 负载测试 |

### 测试工具

- pytest - 测试框架
- pytest-asyncio - 异步测试
- pytest-benchmark - 性能测试
- locust - 压力测试

---

## 1.6 Mock 数据

### 数据生成器

```python
@pytest.fixture
def sample_input():
    return {
        "project_id": "proj-001",
        "world_rules": {"energy": {"essence": {"name": "灵气"}}},
        "cultivation_system": {"realms": ["练气", "筑基"]},
        "options": {"max_level": 10}
    }
        field="value",
        # ...
    )
```

---

## 1.7 测试执行

### 运行测试

```bash
# 运行所有测试
pytest tests/

# 运行单元测试
pytest tests/unit/

# 运行集成测试
pytest tests/integration/

# 生成覆盖率报告
pytest --cov=src --cov-report=html
```

---

## 1.8 测试报告

### 报告模板

| 项目 | 结果 | 详情 |
|------|------|------|
| 单元测试 | 通过率 95% | 200个测试，190个通过，10个失败 |
| 集成测试 | 通过率 90% | 50个测试，45个通过，5个失败 |
| E2E测试 | 通过率 100% | 10个测试全部通过 |
