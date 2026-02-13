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

#### test_generate_plan_success

```python
@pytest.mark.asyncio
async def test_generate_plan_success(foreshadowing_planner, sample_volume_plan, sample_timeline, sample_story_core):
    plan = await foreshadowing_planner.generate_plan(sample_volume_plan, sample_timeline, sample_story_core)
    assert plan.id is not None
    assert len(plan.foreshadowings) > 0
```

#### test_instruction_generation

```python
@pytest.mark.asyncio
async def test_instruction_generation(foreshadowing_service):
    instructions = await foreshadowing_service.get_chapter_instructions("proj-001", 100)
    assert isinstance(instructions, list)
```

**测试用例清单**：

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 生成伏笔计划 | P0 | ✅ |
| TC02 | 伏笔指令生成 | P0 | ✅ |
| TC03 | 过期伏笔检测 | P1 | ⏳ |
| TC04 | 回收一致性校验 | P1 | ⏳ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| engine.volume-structure | 分卷变更 | 伏笔计划重算 |
| engine.chapter-spec | 伏笔指令注入 | 指令准确输出 |

### 测试用例

#### test_integration_with_chapter_spec

```python
@pytest.mark.asyncio
async def test_integration_with_chapter_spec(foreshadowing_service, chapter_spec_engine):
    instructions = await foreshadowing_service.get_chapter_instructions("proj-001", 120)
    spec = await chapter_spec_engine.generate_spec({"chapterNumber": 120, "instructions": instructions})
    assert "foreshadowing" in spec
```

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 计划→注入→回收 | 生成计划→注入指令→回收验证 | 伏笔状态闭环 |

### 测试用例

#### test_end_to_end_scenario

```python
@pytest.mark.asyncio
async def test_end_to_end_scenario(foreshadowing_service):
    plan = await foreshadowing_service.generate_plan_for_project("proj-001")
    instructions = await foreshadowing_service.get_chapter_instructions("proj-001", 10)
    assert plan is not None
    assert isinstance(instructions, list)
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
def sample_story_core():
    return {"theme": "成长", "mainConflict": "逆天改命"}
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
