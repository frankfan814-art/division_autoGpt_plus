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

#### test_generate_story_core_success

```python
@pytest.mark.asyncio
async def test_generate_story_core_success(story_theme_engine, sample_input):
    result = await story_theme_engine.generate_story_core(sample_input)
    assert result.themeSet.primary.name
    assert result.conflictStructure.external
```

**测试用例清单**：

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 生成故事核心 | P0 | ✅ |
| TC02 | 主题冲突检测 | P1 | ⏳ |
| TC03 | 弧光规划覆盖 | P1 | ⏳ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| engine.project-position | 项目定位输入 | 主题生成成功 |

### 测试用例

#### test_integration_with_project_position

```python
@pytest.mark.asyncio
async def test_integration_with_project_position(story_theme_engine, project_positioning):
    result = await story_theme_engine.generate_story_core({
        "projectPositioning": project_positioning
    })
    assert result.themeSet.primary
```

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 生成故事核心 | 输入定位→生成主题→输出StoryCore | 输出完整核心 |

### 测试用例

#### test_end_to_end_scenario

```python
@pytest.mark.asyncio
async def test_end_to_end_scenario(story_theme_engine, sample_input):
    result = await story_theme_engine.generate_story_core(sample_input)
    assert result.finalBoss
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
        "project_positioning": {"genre": "玄幻", "tone": "热血"},
        "protagonist": {"background": "凡人", "personality": "坚韧"},
        "world_context": {"powerSystem": "修炼", "socialStructure": "宗门"}
    }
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
