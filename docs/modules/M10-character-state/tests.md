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

#### test_initialize_states

```python
@pytest.mark.asyncio
async def test_initialize_states(character_state_engine, sample_characters, sample_factions, sample_cultivation):
    result = await character_state_engine.initialize(
        characters=sample_characters,
        factions=sample_factions,
        cultivation_system=sample_cultivation,
        project_id="proj-001"
    )
    assert len(result) == len(sample_characters)
```

#### test_update_state_realm_progression

```python
@pytest.mark.asyncio
async def test_update_state_realm_progression(character_state_engine, sample_state):
    content = "主角成功突破至筑基初期。"
    new_state = await character_state_engine.update_state(
        character_id=sample_state.characterId,
        chapter_content=content,
        chapter_number=10,
        previous_state=sample_state
    )
    assert new_state.realm != sample_state.realm
```

**测试用例清单**：

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 初始化状态 | P0 | ✅ |
| TC02 | 境界提升更新 | P0 | ✅ |
| TC03 | 位置变更更新 | P1 | ⏳ |
| TC04 | 关系变化更新 | P1 | ⏳ |
| TC05 | 状态冲突处理 | P1 | ⏳ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| engine.chapter-generation | 解析章节更新状态 | 角色状态与章节一致 |
| engine.foreshadowing | 伏笔触发影响关系 | 关系边更新 |

### 测试用例

#### test_integration_with_chapter_generation

```python
@pytest.mark.asyncio
async def test_integration_with_chapter_generation(character_state_engine, chapter_content):
    result = await character_state_engine.update_states_from_chapter(
        project_id="proj-001",
        chapter_number=5,
        chapter_content=chapter_content
    )
    assert result.updated_count >= 0
```

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 初始化→生成→更新 | 初始化角色→生成章节→更新状态 | 状态可回溯 |

### 测试用例

#### test_end_to_end_scenario

```python
@pytest.mark.asyncio
async def test_end_to_end_scenario(character_state_engine, sample_characters, sample_factions, sample_cultivation, chapter_content):
    await character_state_engine.initialize(sample_characters, sample_factions, sample_cultivation, "proj-001")
    result = await character_state_engine.update_states_from_chapter(
        project_id="proj-001",
        chapter_number=1,
        chapter_content=chapter_content
    )
    assert result.updated_count >= 0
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
def chapter_content():
    return "主角在山门外偶遇长老，获得入门机会。"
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
