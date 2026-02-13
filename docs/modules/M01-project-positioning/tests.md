# M01 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        5个端到端测试
      /------\
     /  集成  \      20个集成测试
    /----------\
   /   单元测试  \   100+个单元测试
  /--------------\
```

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 |
|------|-----------|
| 核心逻辑 | ≥ 90% |
| API接口 | ≥ 85% |
| 数据模型 | 100% |

### 测试用例

#### test_generate_config_with_full_input

```python
@pytest.mark.asyncio
async def test_generate_config_with_full_input():
    # Given
    engine = ProjectPositioningEngine(config=get_test_config())
    preferences = UserPreferences(
        genre='玄幻',
        targetAudience={
            'age_range': '18-35',
            'gender': 'male'
        },
        scale={
            'total_chapters': 2000,
            'words_per_chapter': 3000
        }
    )

    # When
    config = await engine.generateConfig(preferences)

    # Then
    assert config.genre == '玄幻'
    assert config.target_audience.age_range == '18-35'
    assert config.scale.total_chapters == 2000
    assert config.scale.words_per_chapter == 3000
    assert config.scale.total_words == 6_000_000
```

#### test_generate_config_with_defaults

```python
@pytest.mark.asyncio
async def test_generate_config_with_defaults():
    # Given
    engine = ProjectPositioningEngine(config=get_test_config())
    preferences = UserPreferences()  # 空输入，使用默认值

    # When
    config = await engine.generateConfig(preferences)

    # Then
    assert config is not None
    assert config.genre is not None
    assert config.scale.total_chapters == 2000  # 默认值
```

#### test_validate_constraints_with_clean_content

```python
@pytest.mark.asyncio
async def test_validate_constraints_with_clean_content():
    # Given
    engine = ProjectPositioningEngine(config=get_test_config())
    content = ContentToCheck(
        type='chapter',
        content='这是一段干净的示例内容，没有违规。'
    )

    # When
    result = await engine.validateConstraints(content)

    # Then
    assert result.valid is True
    assert len(result.violations) == 0
```

#### test_validate_constraints_with_violations

```python
@pytest.mark.asyncio
async def test_validate_constraints_with_violations():
    # Given
    engine = ProjectPositioningEngine(config=get_test_config())
    content = ContentToCheck(
        type='chapter',
        content='[包含违规内容]'
    )

    # When
    result = await engine.validateConstraints(content)

    # Then
    assert result.valid is False
    assert len(result.violations) > 0
    assert len(result.suggestions) > 0
```

**测试用例清单**：

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01-001 | 完整输入生成配置 | P0 | ✅ |
| TC01-002 | 空输入使用默认值 | P0 | ✅ |
| TC01-003 | 无效题材类型 | P1 | ⏳ |
| TC01-004 | 无效受众配置 | P1 | ⏳ |
| TC01-005 | 检测政治违规 | P0 | ⏳ |
| TC01-006 | 检测宗教违规 | P0 | ⏳ |
| TC01-007 | 检测暴力违规 | P1 | ⏳ |
| TC01-008 | 风格一致性检查 | P1 | ⏳ |
| TC01-009 | 边界值测试 | P1 | ⏳ |
| TC01-010 | 并发生成配置 | P2 | ⏳ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| - | 无依赖引擎 | 独立运行正常 |

### 测试用例

#### test_config_storage_integration

```python
@pytest.mark.asyncio
async def test_config_storage_integration():
    # 测试配置存储集成
    engine = ProjectPositioningEngine(config=get_test_config())
    config = await engine.generateConfig({})

    # 验证配置被正确存储
    stored = await engine.storage.get(config.id)
    assert stored == config
```

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 完整配置生成流程 | 1.创建引擎→2.生成配置→3.验证配置 | 获得完整有效配置 |
| E2E02 | 违规内容检测流程 | 1.创建引擎→2.检测违规内容→3.获取建议 | 正确识别违规并给出建议 |

### 测试用例

#### test_end_to_end_config_generation

```python
@pytest.mark.asyncio
async def test_end_to_end_config_generation():
    # Given
    orchestrator = Orchestrator()
    request = UserRequest(
        type='init_project',
        config={
            'genre': '玄幻',
            'scale': {'chapters': 2000}
        }
    )

    # When
    result = await orchestrator.execute(request)

    # Then
    assert result.success is True
    assert result.output.config is not None
    assert result.output.config.genre == '玄幻'
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 配置生成时间 | < 500ms | 单元测试 + 计时 |
| 约束检测时间 | < 2s | 单元测试 + 计时 |
| 并发处理能力 | > 100 req/s | 压力测试 |

### 测试工具

- pytest - 测试框架
- pytest-asyncio - 异步测试
- pytest-benchmark - 性能基准测试
- pytest-cov - 覆盖率报告
- locust - 压力测试

---

## 1.6 Mock 数据

### 数据生成器

```python
@pytest.fixture
def sample_preferences():
    return UserPreferences(
        genre='玄幻',
        targetAudience={
            'age_range': '18-35',
            'gender': 'male'
        }
    )

@pytest.fixture
def sample_config():
    return ProjectConfig(
        id='cfg_test',
        name='测试项目',
        genre='玄幻',
        target_audience=AudienceProfile(...),
        scale=ScaleConfig(...),
        restrictions=RestrictionConfig(...),
        style=StyleConfig(...)
    )
```

---

## 1.7 测试执行

### 运行测试

```bash
# 运行M01的所有测试
pytest tests/engines/project-positioning/

# 运行单元测试
pytest tests/engines/project-positioning/unit/

# 运行集成测试
pytest tests/engines/project-positioning/integration/

# 生成覆盖率报告
pytest tests/engines/project-positioning/ --cov=src/engines/project-positioning --cov-report=html
```

---

## 1.8 测试报告

### 报告模板

| 项目 | 结果 | 详情 |
|------|------|------|
| 单元测试 | 通过率 95% | 100个测试，95个通过，5个失败 |
| 集成测试 | 通过率 100% | 20个测试全部通过 |
| E2E测试 | 通过率 100% | 5个测试全部通过 |
| 覆盖率 | 92% | 达到目标 |

---

## 1.9 测试数据

### 测试配置

```python
# tests/fixtures/test_configs.py
TEST_CONFIGS = {
    'minimal': {
        'genre': '玄幻',
    },
    'full': {
        'genre': '玄幻',
        'targetAudience': {...},
        'scale': {...},
        'restrictions': {...},
        'style': {...}
    },
    'invalid_genre': {
        'genre': 'invalid_genre',
    }
}
```

### 测试内容样本

```python
# tests/fixtures/test_content.py
CLEAN_CONTENT = "这是一段干净的示例内容，没有任何违规。"
POLITICAL_VIOLATION = "[包含政治敏感内容]"
RELIGIOUS_VIOLATION = "[包含宗教争议内容]"
VIOLENT_CONTENT = "[过度血腥暴力的内容描述]"
```
