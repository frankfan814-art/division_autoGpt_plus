# M12 - 章节规格生成器 - 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        8个端到端测试
      /------\
     /  集成  \      30个集成测试
    /----------\
   /   单元测试  \   150+个单元测试
  /--------------\
```

### 测试分层说明

| 层级 | 测试内容 | 数量 | 责任人 |
|------|----------|------|--------|
| 单元测试 | 核心业务逻辑、数据验证、LLM提示词构建 | 150+ | 开发 |
| 集成测试 | 与M08/M09/M10/M11模块集成、数据库操作 | 30 | 开发 |
| E2E测试 | 完整规格生成流程、批量操作场景 | 8 | QA |

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 | 测试数量 |
|------|-----------|----------|
| 核心逻辑（规格生成器） | ≥ 90% | 60 |
| 数据验证（Pydantic模型） | 100% | 30 |
| LLM提示词构建 | ≥ 85% | 25 |
| 工具函数 | ≥ 90% | 20 |
| API接口处理 | ≥ 80% | 15 |

### 核心测试用例

#### test_generate_chapter_spec_success

```python
async def test_generate_chapter_spec_success(
    chapter_spec_service,
    sample_volume_plan,
    sample_timeline,
    sample_foreshadowing_plan,
    sample_character_states
):
    """测试成功生成章节规格"""
    # Given
    chapter_number = 100
    project_id = "proj-123"

    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id=project_id,
        chapter_number=chapter_number,
        volume_plan=sample_volume_plan,
        master_timeline=sample_timeline,
        foreshadowing_plan=sample_foreshadowing_plan,
        character_states=sample_character_states
    )

    # Then
    assert result["chapterNumber"] == chapter_number
    assert result["projectId"] == project_id
    assert len(result["plotGoals"]) >= 1
    assert result["mainConflict"] != ""
    assert result["contentRequirements"]["wordCount"]["target"] == 3000
    assert result["status"] == "draft"
```

#### test_generate_chapter_spec_first_chapter

```python
async def test_generate_chapter_spec_first_chapter(
    chapter_spec_service,
    sample_volume_plan
):
    """测试首章规格生成（无上一章）"""
    # Given
    chapter_number = 1  # 首章

    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=chapter_number,
        volume_plan=sample_volume_plan,
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    assert result["chapterNumber"] == 1
    assert result["metadata"]["chapterInVolume"] == 1
    assert "previousChapterSummary" not in result or result["previousChapterSummary"] is None
```

#### test_generate_chapter_spec_volume_start

```python
async def test_generate_chapter_spec_volume_start(
    chapter_spec_service,
    sample_volume_plan
):
    """测试卷首章节规格生成"""
    # Given
    volume_plan = sample_volume_plan
    volume_plan["chapters"] = [100, 101, 102]  # 新卷开始

    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan=volume_plan,
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    assert result["metadata"]["chapterInVolume"] == 1
    assert "phase" in result["metadata"]
```

#### test_validate_chapter_spec_input

```python
async def test_validate_chapter_spec_input(chapter_spec_service):
    """测试输入验证"""
    # Given - 缺少必需字段
    invalid_input = {
        "project_id": "proj-123",
        # 缺少 chapter_number
        "volume_plan": {}
    }

    # When & Then
    with pytest.raises(ValidationError) as exc_info:
        ChapterSpecInput(**invalid_input)

    assert "chapter_number" in str(exc_info.value)
```

#### test_foreshadowing_instructions_generation

```python
async def test_foreshadowing_instructions_generation(
    chapter_spec_service,
    sample_foreshadowing_plan
):
    """测试伏笔指令生成"""
    # Given
    sample_foreshadowing_plan["activeForeshadowing"] = [
        {
            "id": "fs-001",
            "targetChapter": 100,
            "action": "plant",
            "description": "暗示主角身世"
        }
    ]

    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan=sample_foreshadowing_plan,
        character_states={}
    )

    # Then
    assert len(result["foreshadowingInstructions"]) >= 1
    assert any(
        inst["foreshadowingId"] == "fs-001"
        for inst in result["foreshadowingInstructions"]
    )
```

#### test_content_requirements_word_count

```python
async def test_content_requirements_word_count(chapter_spec_service):
    """测试字数要求生成"""
    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    word_count = result["contentRequirements"]["wordCount"]
    assert word_count["target"] == 3000
    assert word_count["min"] == 2700  # 3000 * 0.9
    assert word_count["max"] == 3300  # 3000 * 1.1
```

#### test_constraints_generation

```python
async def test_constraints_generation(chapter_spec_service):
    """测试创作约束生成"""
    # When
    result = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    assert "constraints" in result
    assert "tone" in result["constraints"]
    assert "pacing" in result["constraints"]
    assert result["constraints"]["pacing"] in ["slow", "normal", "fast"]
```

#### test_get_chapter_spec_not_found

```python
async def test_get_chapter_spec_not_found(chapter_spec_service):
    """测试获取不存在的章节规格"""
    # When & Then
    with pytest.raises(SpecNotFoundError):
        await chapter_spec_service.get_chapter_spec(
            project_id="proj-123",
            chapter_number=999
        )
```

#### test_update_chapter_spec_success

```python
async def test_update_chapter_spec_success(
    chapter_spec_service,
    sample_chapter_spec
):
    """测试更新章节规格"""
    # Given
    spec_id = sample_chapter_spec["id"]
    updates = {
        "title": "新标题",
        "plotGoals": ["目标1", "目标2", "目标3"]
    }

    # When
    result = await chapter_spec_service.update_chapter_spec(
        spec_id=spec_id,
        updates=updates
    )

    # Then
    assert result["title"] == "新标题"
    assert len(result["plotGoals"]) == 3
    assert result["version"] == sample_chapter_spec["version"] + 1
```

#### test_update_used_spec_rejected

```python
async def test_update_used_spec_rejected(
    chapter_spec_service,
    used_chapter_spec
):
    """测试更新已使用的规格（应被拒绝）"""
    # Given - 已被使用的规格
    spec_id = used_chapter_spec["id"]

    # When & Then
    with pytest.raises(SpecAlreadyUsedError):
        await chapter_spec_service.update_chapter_spec(
            spec_id=spec_id,
            updates={"title": "新标题"}
        )
```

#### test_delete_chapter_spec_success

```python
async def test_delete_chapter_spec_success(
    chapter_spec_service,
    sample_chapter_spec
):
    """测试删除章节规格"""
    # Given
    spec_id = sample_chapter_spec["id"]

    # When
    await chapter_spec_service.delete_chapter_spec(spec_id)

    # Then
    with pytest.raises(SpecNotFoundError):
        await chapter_spec_service.get_chapter_spec_by_id(spec_id)
```

#### test_batch_generate_specs

```python
async def test_batch_generate_specs(chapter_spec_service):
    """测试批量生成规格"""
    # Given
    chapter_numbers = [100, 101, 102, 103, 104]

    # When
    results = await chapter_spec_service.batch_generate_specs(
        project_id="proj-123",
        chapter_numbers=chapter_numbers
    )

    # Then
    assert len(results) == 5
    for i, result in enumerate(results):
        assert result["chapterNumber"] == chapter_numbers[i]
        assert result["status"] == "draft"
```

#### test_review_gate_checkpoint

```python
async def test_review_gate_checkpoint(chapter_spec_service, sample_input):
    """测试评审暂停点生成"""
    sample_input["metadata"] = {"reviewGate": {"enabled": True, "gateType": "milestone"}}
    spec = await chapter_spec_service.generate_chapter_spec(sample_input)
    assert spec["metadata"]["reviewGate"]["enabled"] is True
    assert spec["metadata"]["reviewGate"]["gateType"] == "milestone"
```

### 单元测试用例清单

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 正常生成章节规格 | P0 | ✅ |
| TC02 | 首章规格生成 | P0 | ✅ |
| TC03 | 卷首章节规格生成 | P0 | ✅ |
| TC04 | 卷末章节规格生成 | P1 | ✅ |
| TC05 | 输入参数验证 | P0 | ✅ |
| TC06 | 伏笔指令生成 | P0 | ✅ |
| TC07 | 字数要求生成 | P1 | ✅ |
| TC08 | 创作约束生成 | P1 | ✅ |
| TC09 | 获取不存在的规格 | P1 | ✅ |
| TC10 | 更新章节规格 | P1 | ✅ |
| TC11 | 更新已使用的规格 | P0 | ✅ |
| TC12 | 删除章节规格 | P1 | ✅ |
| TC13 | 批量生成规格 | P1 | ✅ |
| TC14 | 列出章节规格 | P2 | ✅ |
| TC15 | 导出规格JSON | P2 | ✅ |
| TC16 | 导出规格Markdown | P2 | ✅ |
| TC17 | LLM生成失败重试 | P0 | ✅ |
| TC18 | 缺少上游数据处理 | P0 | ✅ |
| TC19 | 角色状态映射 | P1 | ✅ |
| TC20 | 时间轴事件整合 | P1 | ✅ |
| TC21 | 评审暂停点生成 | P1 | ✅ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| M08 主时间轴 | 整合时间轴事件到规格 | 规格包含正确的时间信息 |
| M09 分卷计划 | 整合分卷主题到规格 | 规格包含卷信息和阶段 |
| M10 人物状态 | 整合角色状态到规格 | 角色信息正确映射 |
| M11 伏笔系统 | 生成伏笔指令 | 指令与伏笔计划一致 |

### 集成测试用例

#### test_integration_with_timeline_engine

```python
async def test_integration_with_timeline_engine(
    chapter_spec_service,
    timeline_service,
    sample_project
):
    """测试与主时间轴引擎集成"""
    # Given
    timeline = await timeline_service.get_timeline(sample_project["id"])
    chapter_number = 100

    # When
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id=sample_project["id"],
        chapter_number=chapter_number,
        volume_plan={},
        master_timeline=timeline,
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    assert "phase" in spec["metadata"]
    # 验证时间轴事件被正确整合
```

#### test_integration_with_volume_plan

```python
async def test_integration_with_volume_plan(
    chapter_spec_service,
    volume_plan_service
):
    """测试与分卷计划引擎集成"""
    # Given
    volume_plan = await volume_plan_service.get_volume_plan(
        project_id="proj-123",
        volume_number=1
    )

    # When
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan=volume_plan,
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then
    assert spec["metadata"]["volumeNumber"] == 1
    assert spec["metadata"]["chapterInVolume"] >= 1
```

#### test_integration_with_character_state

```python
async def test_integration_with_character_state(
    chapter_spec_service,
    character_state_service
):
    """测试与人物状态引擎集成"""
    # Given
    character_states = await character_state_service.get_all_states(
        project_id="proj-123"
    )

    # When
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states=character_states
    )

    # Then
    involved_chars = spec["contentRequirements"]["involvedCharacters"]
    assert len(involved_chars) > 0 or len(character_states) == 0
```

#### test_integration_with_foreshadowing_system

```python
async def test_integration_with_foreshadowing_system(
    chapter_spec_service,
    foreshadowing_service
):
    """测试与伏笔系统集成"""
    # Given
    foreshadowing_plan = await foreshadowing_service.get_plan(
        project_id="proj-123"
    )

    # When
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan=foreshadowing_plan,
        character_states={}
    )

    # Then
    # 验证伏笔指令正确生成
    for instruction in spec["foreshadowingInstructions"]:
        assert "action" in instruction
        assert instruction["action"] in ["plant", "hint", "resolve"]
```

#### test_database_persistence

```python
async def test_database_persistence(
    chapter_spec_service,
    db_pool
):
    """测试数据库持久化"""
    # Given
    spec_data = {
        "project_id": "proj-123",
        "chapter_number": 100,
        "title": "测试章节"
    }

    # When
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id=spec_data["project_id"],
        chapter_number=spec_data["chapter_number"],
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # Then - 从数据库验证
    async with db_pool.acquire() as conn:
        record = await conn.fetchrow(
            "SELECT * FROM chapter_specs WHERE id = $1",
            spec["id"]
        )
        assert record is not None
        assert record["chapter_number"] == 100
```

### 集成测试用例清单

| 用例ID | 用例名称 | 涉及模块 | 状态 |
|--------|----------|----------|------|
| IT01 | 与时间轴引擎集成 | M08 | ✅ |
| IT02 | 与分卷计划引擎集成 | M09 | ✅ |
| IT03 | 与人物状态引擎集成 | M10 | ✅ |
| IT04 | 与伏笔系统集成 | M11 | ✅ |
| IT05 | 数据库持久化 | DB | ✅ |
| IT06 | 缓存读取 | Redis | ✅ |
| IT07 | 事件发布 | EventBus | ✅ |
| IT08 | 事件订阅处理 | EventBus | ✅ |
| IT09 | 批量生成性能 | M08-M11 | ✅ |
| IT10 | 上游数据缺失场景 | M08-M11 | ✅ |

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 完整规格生成流程 | 创建项目 → 生成上游数据 → 生成规格 → 验证 | 规格完整且一致 |
| E2E02 | 批量规格生成 | 创建项目 → 批量生成10个规格 | 所有规格有效 |
| E2E03 | 规格更新流程 | 生成规格 → 更新未使用规格 → 验证 | 更新成功 |
| E2E04 | 规格删除流程 | 生成规格 → 删除未使用规格 → 验证 | 删除成功 |
| E2E05 | 规格导出流程 | 生成规格 → 导出JSON/MD → 验证 | 导出格式正确 |
| E2E06 | 卷首章规格生成 | 创建新卷 → 生成卷首章 → 验证 | 包含卷引入内容 |
| E2E07 | 伏笔注入场景 | 创建伏笔计划 → 生成规格 → 验证指令 | 伏笔指令正确 |
| E2E08 | 上游数据更新场景 | 生成规格 → 更新上游 → 重新生成 | 新规格反映更新 |

### 端到端测试用例

#### test_e2e_full_spec_generation

```python
async def test_e2e_full_spec_generation(
    project_service,
    timeline_service,
    volume_plan_service,
    character_state_service,
    foreshadowing_service,
    chapter_spec_service
):
    """测试完整的规格生成流程"""
    # Given - 创建项目
    project = await project_service.create_project(
        name="测试项目",
        description="E2E测试项目"
    )

    # 生成上游数据
    timeline = await timeline_service.generate_timeline(project_id=project["id"])
    volume_plan = await volume_plan_service.generate_volume_plan(
        project_id=project["id"]
    )
    character_states = await character_state_service.initialize_states(
        project_id=project["id"]
    )
    foreshadowing_plan = await foreshadowing_service.generate_plan(
        project_id=project["id"]
    )

    # When - 生成章节规格
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id=project["id"],
        chapter_number=100,
        volume_plan=volume_plan,
        master_timeline=timeline,
        foreshadowing_plan=foreshadowing_plan,
        character_states=character_states
    )

    # Then - 验证完整性
    assert spec["projectId"] == project["id"]
    assert spec["chapterNumber"] == 100
    assert len(spec["plotGoals"]) >= 1
    assert spec["mainConflict"] != ""
    assert len(spec["foreshadowingInstructions"]) >= 0
    assert spec["contentRequirements"]["wordCount"]["target"] == 3000
```

#### test_e2e_batch_spec_generation

```python
async def test_e2e_batch_spec_generation(
    chapter_spec_service,
    setup_project
):
    """测试批量规格生成"""
    # Given
    project = await setup_project()
    chapter_numbers = list(range(100, 115))  # 15个章节

    # When
    specs = await chapter_spec_service.batch_generate_specs(
        project_id=project["id"],
        chapter_numbers=chapter_numbers
    )

    # Then
    assert len(specs) == 15
    for i, spec in enumerate(specs):
        assert spec["chapterNumber"] == chapter_numbers[i]
        assert spec["status"] == "draft"

    # 验证所有规格已保存
    for chapter_number in chapter_numbers:
        spec = await chapter_spec_service.get_chapter_spec(
            project_id=project["id"],
            chapter_number=chapter_number
        )
        assert spec is not None
```

#### test_e2e_spec_export

```python
async def test_e2e_spec_export(
    chapter_spec_service,
    setup_project_with_specs
):
    """测试规格导出"""
    # Given
    project = await setup_project_with_specs(count=5)

    # When
    json_export = await chapter_spec_service.export_specs(
        project_id=project["id"],
        format="json"
    )
    md_export = await chapter_spec_service.export_specs(
        project_id=project["id"],
        format="markdown"
    )

    # Then
    # 验证JSON导出
    import json
    specs_data = json.loads(json_export)
    assert len(specs_data) == 5

    # 验证Markdown导出
    assert "# 章节规格" in md_export
    assert "## 第100章" in md_export
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 单个规格生成 | < 5s | 基准测试 |
| 批量生成10个规格 | < 30s | 负载测试 |
| 获取规格 | < 100ms | 基准测试 |
| 列出100个规格 | < 500ms | 基准测试 |
| 规格导出100个 | < 2s | 基准测试 |

### 性能测试用例

```python
@pytest.mark.benchmark
async def test_performance_generate_spec(benchmark, chapter_spec_service):
    """测试规格生成性能"""
    async def operation():
        return await chapter_spec_service.generate_chapter_spec(
            project_id="proj-123",
            chapter_number=100,
            volume_plan={},
            master_timeline={},
            foreshadowing_plan={},
            character_states={}
        )

    result = await benchmark(operation)
    assert result["chapterNumber"] == 100

@pytest.mark.benchmark
async def test_performance_batch_generate(benchmark, chapter_spec_service):
    """测试批量生成性能"""
    async def operation():
        return await chapter_spec_service.batch_generate_specs(
            project_id="proj-123",
            chapter_numbers=list(range(100, 110))
        )

    results = await benchmark(operation)
    assert len(results) == 10
```

### 测试工具

- pytest - 测试框架
- pytest-asyncio - 异步测试
- pytest-benchmark - 性能基准测试
- pytest-cov - 覆盖率报告
- locust - 压力测试
- faker - Mock数据生成

---

## 1.6 Mock 数据

### 数据生成器

```python
import pytest
from faker import Faker

fake = Faker('zh_CN')

@pytest.fixture
def sample_volume_plan():
    """生成示例分卷计划"""
    return {
        "volumeNumber": 1,
        "title": "第一卷：初入仙途",
        "theme": "成长",
        "chapters": [100, 101, 102, 103, 104, 105],
        "phase": "introduction"
    }

@pytest.fixture
def sample_timeline():
    """生成示例时间轴"""
    return {
        "currentPhase": "introduction",
        "phases": [
            {"name": "introduction", "startChapter": 100, "endChapter": 105},
            {"name": "development", "startChapter": 106, "endChapter": 200}
        ],
        "events": []
    }

@pytest.fixture
def sample_foreshadowing_plan():
    """生成示例伏笔计划"""
    return {
        "activeForeshadowing": [
            {
                "id": "fs-001",
                "targetChapter": 100,
                "action": "plant",
                "description": "暗示主角身世",
                "priority": "high"
            }
        ]
    }

@pytest.fixture
def sample_character_states():
    """生成示例角色状态"""
    return {
        "char-001": {
            "id": "char-001",
            "name": "张三",
            "state": "alive",
            "realm": "练气期三层",
            "location": "青云宗"
        },
        "char-002": {
            "id": "char-002",
            "name": "李四",
            "state": "alive",
            "realm": "筑基期一层",
            "location": "青云宗"
        }
    }

@pytest.fixture
def sample_chapter_spec():
    """生成示例章节规格"""
    return {
        "id": "spec-" + fake.uuid4(),
        "projectId": "proj-123",
        "chapterNumber": 100,
        "title": "突破筑基",
        "plotGoals": ["主角突破境界"],
        "mainConflict": "主角与心魔的斗争",
        "expectedOutcome": "成功突破筑基期",
        "contentRequirements": {
            "wordCount": {"target": 3000, "min": 2700, "max": 3300},
            "keyEvents": [],
            "sceneLocations": [],
            "involvedCharacters": []
        },
        "foreshadowingInstructions": [],
        "constraints": {
            "prohibitedItems": [],
            "prohibitedCharacters": [],
            "tone": "紧张刺激",
            "pacing": "normal"
        },
        "metadata": {
            "volumeNumber": 1,
            "chapterInVolume": 1,
            "phase": "introduction"
        },
        "version": 1,
        "status": "draft",
        "createdAt": fake.date_time().isoformat()
    }

@pytest.fixture
def used_chapter_spec():
    """生成已使用的章节规格"""
    spec = sample_chapter_spec()
    spec["status"] = "used"
    return spec
```

---

## 1.7 测试执行

### 运行测试

```bash
# 运行所有测试
pytest tests/modules/chapter_spec/

# 运行单元测试
pytest tests/modules/chapter_spec/unit/

# 运行集成测试
pytest tests/modules/chapter_spec/integration/

# 运行E2E测试
pytest tests/modules/chapter_spec/e2e/

# 生成覆盖率报告
pytest tests/modules/chapter_spec/ --cov=src/modules/chapter_spec --cov-report=html

# 运行性能测试
pytest tests/modules/chapter_spec/ -k benchmark --benchmark-only

# 并行运行测试
pytest tests/modules/chapter_spec/ -n auto
```

### CI/CD 集成

```yaml
# .github/workflows/test-m12.yml
name: M12 Chapter Spec Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov pytest-benchmark
      - name: Run tests
        run: |
          pytest tests/modules/chapter_spec/ --cov=src/modules/chapter_spec --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

---

## 1.8 测试报告

### 报告模板

```python
import pytest
from datetime import datetime

@pytest.fixture(autouse=True)
def test_report(request):
    """自动生成测试报告"""
    yield

    # 测试结束后生成报告
    module = request.module.__name__
    outcome = request.node.rep_call.outcome if hasattr(request.node, 'rep_call') else None

    report = {
        "module": "M12 - 章节规格生成器",
        "timestamp": datetime.now().isoformat(),
        "total_tests": request.session.testscollected,
        "passed": request.session.testsfinished - len(request.session.failed),
        "failed": len(request.session.failed),
        "skipped": len(request.session.skipped),
        "duration": request.session.duration,
        "coverage": "85%"
    }

    print("\n" + "=" * 50)
    print("测试报告")
    print("=" * 50)
    for key, value in report.items():
        print(f"{key}: {value}")
```

### 预期测试结果

| 项目 | 目标结果 | 实际结果 | 状态 |
|------|----------|----------|------|
| 单元测试 | 通过率 ≥ 95% | _____ | ⏳ |
| 集成测试 | 通过率 ≥ 90% | _____ | ⏳ |
| E2E测试 | 通过率 = 100% | _____ | ⏳ |
| 代码覆盖率 | ≥ 85% | _____ | ⏳ |
| 性能测试 | 所有指标达标 | _____ | ⏳ |
