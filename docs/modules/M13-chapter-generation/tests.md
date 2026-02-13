# M13 - 章节生成器 - 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        6个端到端测试
      /------\
     /  集成  \      25个集成测试
    /----------\
   /   单元测试  \   120+个单元测试
  /--------------\
```

### 测试分层说明

| 层级 | 测试内容 | 数量 | 责任人 |
|------|----------|------|--------|
| 单元测试 | 内容生成、RAG检索、元信息提取 | 120+ | 开发 |
| 集成测试 | 与M12/M14集成、LLM调用 | 25 | 开发 |
| E2E测试 | 完整章节生成流程 | 6 | QA |

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 | 测试数量 |
|------|-----------|----------|
| 核心逻辑（内容生成器） | ≥ 90% | 50 |
| RAG检索服务 | ≥ 85% | 25 |
| 元信息提取 | ≥ 85% | 20 |
| 字数验证 | ≥ 90% | 10 |
| API接口处理 | ≥ 80% | 15 |

### 核心测试用例

#### test_generate_chapter_success

```python
async def test_generate_chapter_success(
    chapter_generation_service,
    sample_chapter_spec,
    mock_llm_response,
    mock_retrieval_service
):
    """测试成功生成章节"""
    # Given
    mock_retrieval_service.retrieve_facts.return_value = []
    mock_llm_response.choices = [
        Mock(message=Mock(content="炼心塔内，灵气缭绕...\n\n（约3000字正文）"))
    ]

    # When
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_chapter_spec
    )

    # Then
    assert result["chapterNumber"] == sample_chapter_spec["chapterNumber"]
    assert result["projectId"] == "proj-123"
    assert len(result["content"]) >= 2700  # 最小字数
    assert len(result["content"]) <= 3300  # 最大字数
    assert result["status"] == "draft"
    assert "citations" in result
```

#### test_generate_chapter_with_previous_summaries

```python
async def test_generate_chapter_with_previous_summaries(
    chapter_generation_service,
    sample_chapter_spec
):
    """测试带前文摘要的章节生成"""
    # Given
    previous_summaries = [
        "第九十九章主角进入炼心塔",
        "第九十八章主角获得突破丹药"
    ]

    # When
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_chapter_spec,
        previous_summaries=previous_summaries
    )

    # Then
    # 验证前文摘要被正确使用
    assert result["metadata"]["wordCount"] >= 2700
    assert "citations" in result
```

#### test_rag_fact_retrieval

```python
async def test_rag_fact_retrieval(
    fact_retrieval_service,
    sample_project
):
    """测试RAG事实检索"""
    # Given
    query = "主角突破筑基期的方法"
    options = {
        "topK": 10,
        "minRelevanceScore": 0.7
    }

    # When
    facts = await fact_retrieval_service.retrieve_facts(
        query=query,
        project_id=sample_project["id"],
        options=options
    )

    # Then
    assert len(facts) <= 10
    for fact in facts:
        assert "id" in fact
        assert "content" in fact
        assert fact.get("relevanceScore", 0) >= 0.7
```

#### test_metadata_extraction

```python
async def test_metadata_extraction(
    chapter_generation_service,
    mock_llm_metadata_response
):
    """测试元信息提取"""
    # Given
    mock_llm_metadata_response = {
        "emotions": ["紧张", "期待"],
        "conflicts": ["内心挣扎"],
        "foreshadowing": {
            "plant": ["神秘血玉"],
            "resolve": []
        }
    }

    # When
    metadata = await chapter_generation_service._extract_metadata(
        content="章节正文...",
        llm_response=mock_llm_metadata_response
    )

    # Then
    assert metadata["emotions"] == ["紧张", "期待"]
    assert metadata["conflicts"] == ["内心挣扎"]
    assert len(metadata["foreshadowing"]["plant"]) == 1
```

#### test_word_count_validation

```python
async def test_word_count_validation(chapter_generation_service):
    """测试字数验证"""
    # Given - 目标3000字
    target_word_count = 3000
    min_word_count = 2700  # 3000 * 0.9
    max_word_count = 3300  # 3000 * 1.1

    # When - 生成内容
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec={
            "chapterNumber": 100,
            "contentRequirements": {
                "wordCount": {"target": target_word_count, "min": min_word_count, "max": max_word_count}
            }
        }
    )

    # Then - 验证字数在范围内
    actual_word_count = len(result["content"])
    assert min_word_count <= actual_word_count <= max_word_count
```

#### test_word_count_too_short

```python
async def test_word_count_too_short(
    chapter_generation_service,
    sample_chapter_spec,
    mock_llm_short_response
):
    """测试字数不足时的处理"""
    # Given - 生成内容过短
    mock_llm_short_response.choices = [
        Mock(message=Mock(content="短内容"))
    ]

    # When & Then
    with pytest.raises(WordCountOutOfRange):
        await chapter_generation_service.generate_chapter(
            project_id="proj-123",
            chapter_spec=sample_chapter_spec
        )
```

#### test_word_count_too_long

```python
async def test_word_count_too_long(
    chapter_generation_service,
    sample_chapter_spec,
    mock_llm_long_response
):
    """测试字数过多时的处理"""
    # Given - 生成内容过长
    long_content = "内容" * 5000  # 超过最大限制
    mock_llm_long_response.choices = [
        Mock(message=Mock(content=long_content))
    ]

    # When - 应自动截断或请求重新生成
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_chapter_spec
    )

    # Then
    assert len(result["content"]) <= 3300
```

#### test_get_chapter_not_found

```python
async def test_get_chapter_not_found(chapter_generation_service):
    """测试获取不存在的章节"""
    # When & Then
    with pytest.raises(ChapterNotFoundError):
        await chapter_generation_service.get_chapter(
            project_id="proj-123",
            chapter_number=999
        )
```

#### test_update_published_chapter_rejected

```python
async def test_update_published_chapter_rejected(
    chapter_generation_service,
    published_chapter
):
    """测试更新已发布章节（应被拒绝）"""
    # Given - 已发布的章节
    chapter_id = published_chapter["id"]

    # When & Then
    with pytest.raises(ChapterAlreadyPublished):
        await chapter_generation_service.update_chapter(
            chapter_id=chapter_id,
            updates={"content": "新内容"}
        )
```

#### test_manual_edit_records_history

```python
async def test_manual_edit_records_history(
    chapter_generation_service,
    draft_chapter
):
    """测试人工编辑记录版本历史"""
    chapter_id = draft_chapter["id"]

    updated = await chapter_generation_service.update_chapter(
        chapter_id=chapter_id,
        updates={"content": "人工修订后的正文"},
        editor_id="editor-001",
        editor_role="editor",
        reason="修正逻辑矛盾",
        patch_summary="调整战力描述与时间线"
    )

    assert updated["editHistory"]
    assert updated["editHistory"][-1]["editorId"] == "editor-001"
```

#### test_citations_tracking

```python
async def test_citations_tracking(
    chapter_generation_service,
    sample_chapter_spec,
    mock_retrieval_service
):
    """测试引用清单生成"""
    # Given
    mock_facts = [
        {"id": "setting-001", "content": "炼心塔是突破圣地"},
        {"id": "fact-123", "content": "筑基期需要突破瓶颈"}
    ]
    mock_retrieval_service.retrieve_facts.return_value = mock_facts

    # When
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_chapter_spec
    )

    # Then
    assert "citations" in result
    assert "setting-001" in result["citations"]
    assert "fact-123" in result["citations"]
```

#### test_regenerate_chapter

```python
async def test_regenerate_chapter(
    chapter_generation_service,
    existing_chapter
):
    """测试重新生成章节"""
    # Given
    chapter_id = existing_chapter["id"]
    reason = "质量不达标，需要重写"

    # When
    result = await chapter_generation_service.regenerate_chapter(
        chapter_id=chapter_id,
        reason=reason
    )

    # Then
    assert result["id"] == chapter_id
    assert result["version"] == existing_chapter["version"] + 1
    # 内容应该不同
    assert result["content"] != existing_chapter["content"]
```

### 单元测试用例清单

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 正常生成章节 | P0 | ✅ |
| TC02 | 带前文摘要生成 | P0 | ✅ |
| TC03 | RAG事实检索 | P0 | ✅ |
| TC04 | 元信息提取 | P0 | ✅ |
| TC05 | 字数验证 | P0 | ✅ |
| TC06 | 字数不足处理 | P1 | ✅ |
| TC07 | 字数过多处理 | P1 | ✅ |
| TC08 | 获取不存在的章节 | P1 | ✅ |
| TC09 | 更新已发布章节 | P0 | ✅ |
| TC10 | 引用清单生成 | P0 | ✅ |
| TC11 | 重新生成章节 | P1 | ✅ |
| TC12 | 批量生成章节 | P1 | ✅ |
| TC13 | 导出章节Markdown | P2 | ✅ |
| TC14 | 导出章节HTML | P2 | ✅ |
| TC15 | LLM生成失败重试 | P0 | ✅ |
| TC16 | RAG检索失败回退 | P0 | ✅ |
| TC17 | 伏笔指令执行 | P1 | ✅ |
| TC18 | 人工编辑记录版本 | P1 | ✅ |
| TC18 | 风格约束应用 | P1 | ✅ |
| TC19 | 节奏控制验证 | P2 | ✅ |
| TC20 | 版本管理 | P1 | ✅ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| M12 章节规格 | 使用规格生成章节 | 章节符合规格要求 |
| M14 质量审核 | 生成后自动审核 | 质量报告正确生成 |

### 集成测试用例

#### test_integration_with_chapter_spec

```python
async def test_integration_with_chapter_spec(
    chapter_generation_service,
    chapter_spec_service
):
    """测试与M12章节规格引擎集成"""
    # Given
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id="proj-123",
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # When
    chapter = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=spec
    )

    # Then
    assert chapter["chapterNumber"] == spec["chapterNumber"]
    assert chapter["title"] == spec["title"] or chapter["title"] != ""
    # 验证字数符合规格要求
    word_count = chapter["metadata"]["wordCount"]
    assert spec["contentRequirements"]["wordCount"]["min"] <= word_count
    assert word_count <= spec["contentRequirements"]["wordCount"]["max"]
```

#### test_integration_with_quality_review

```python
async def test_integration_with_quality_review(
    chapter_generation_service,
    quality_review_service
):
    """测试与M14质量审核引擎集成"""
    # Given - 生成章节
    chapter = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_spec
    )

    # When - 质量审核
    report = await quality_review_service.review_chapter(
        chapter_content=chapter,
        chapter_spec=sample_spec,
        fact_store={}
    )

    # Then
    assert report["totalScore"] >= 0
    assert report["totalScore"] <= 100
    assert "decision" in report
```

#### test_llm_service_integration

```python
async def test_llm_service_integration(
    chapter_generation_service,
    llm_service
):
    """测试与LLM服务集成"""
    # Given
    llm_service.set_model("gpt-4o")

    # When
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_spec
    )

    # Then
    assert result["metadata"]["llmModel"] == "gpt-4o"
    assert result["metadata"]["llmTokens"]["prompt"] > 0
    assert result["metadata"]["llmTokens"]["completion"] > 0
```

#### test_database_storage_integration

```python
async def test_database_storage_integration(
    chapter_generation_service,
    db_pool
):
    """测试数据库存储"""
    # When - 生成章节
    result = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_spec
    )

    # Then - 验证数据库存储
    async with db_pool.acquire() as conn:
        record = await conn.fetchrow(
            "SELECT * FROM chapters WHERE id = $1",
            result["id"]
        )
        assert record is not None
        assert record["chapter_number"] == result["chapterNumber"]
        assert record["content"] == result["content"]
```

### 集成测试用例清单

| 用例ID | 用例名称 | 涉及模块 | 状态 |
|--------|----------|----------|------|
| IT01 | 与M12章节规格集成 | M12 | ✅ |
| IT02 | 与M14质量审核集成 | M14 | ✅ |
| IT03 | 与LLM服务集成 | LLM | ✅ |
| IT04 | 数据库存储集成 | DB | ✅ |
| IT05 | 文件存储集成 | S3/FS | ✅ |
| IT06 | Redis缓存集成 | Redis | ✅ |
| IT07 | 事件总线集成 | EventBus | ✅ |
| IT08 | 批量生成流程 | M12 | ✅ |
| IT09 | 重写触发流程 | M14 | ✅ |
| IT10 | 章节发布流程 | Pub | ✅ |

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 完整章节生成流程 | 生成规格 → 生成章节 → 质量审核 | 章节符合所有要求 |
| E2E02 | 章节重写流程 | 生成章节 → 质量失败 → 重写 | 重写后质量提升 |
| E2E03 | 批量章节生成 | 生成10个规格 → 批量生成 | 所有章节有效 |
| E2E04 | 章节发布流程 | 生成 → 审核 → 发布 | 发布成功 |
| E2E05 | RAG检索场景 | 检索设定 → 生成章节 | 设定正确引用 |
| E2E06 | 版本回退场景 | 生成 → 更新 → 回退 | 版本正确管理 |

### 端到端测试用例

#### test_e2e_full_chapter_generation

```python
async def test_e2e_full_chapter_generation(
    project_service,
    chapter_spec_service,
    chapter_generation_service,
    quality_review_service
):
    """测试完整章节生成流程"""
    # Given - 创建项目
    project = await project_service.create_project(
        name="测试项目",
        description="E2E测试"
    )

    # 生成章节规格
    spec = await chapter_spec_service.generate_chapter_spec(
        project_id=project["id"],
        chapter_number=100,
        volume_plan={},
        master_timeline={},
        foreshadowing_plan={},
        character_states={}
    )

    # When - 生成章节
    chapter = await chapter_generation_service.generate_chapter(
        project_id=project["id"],
        chapter_spec=spec
    )

    # 质量审核
    report = await quality_review_service.review_chapter(
        chapter_content=chapter,
        chapter_spec=spec,
        fact_store={}
    )

    # Then - 验证完整流程
    assert chapter["chapterNumber"] == 100
    assert 2700 <= chapter["metadata"]["wordCount"] <= 3300
    assert report["decision"] in ["approve", "rewrite", "manual_review"]
```

#### test_e2e_chapter_rewrite_flow

```python
async def test_e2e_chapter_rewrite_flow(
    chapter_generation_service,
    quality_review_service,
    sample_chapter
):
    """测试章节重写流程"""
    # Given - 质量不达标的章节
    report = await quality_review_service.review_chapter(
        chapter_content=sample_chapter,
        chapter_spec={},
        fact_store={}
    )
    assert report["decision"] == "rewrite"

    # When - 触发重写
    rewritten_chapter = await chapter_generation_service.regenerate_chapter(
        chapter_id=sample_chapter["id"],
        reason="质量审核不通过"
    )

    # 再次审核
    new_report = await quality_review_service.review_chapter(
        chapter_content=rewritten_chapter,
        chapter_spec={},
        fact_store={}
    )

    # Then - 质量应该有所提升
    assert new_report["totalScore"] >= report["totalScore"]
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 单个章节生成 | < 30s | 基准测试 |
| 批量生成10个章节 | < 5min | 负载测试 |
| RAG检索 | < 2s | 基准测试 |
| 获取章节 | < 200ms | 基准测试 |

### 性能测试用例

```python
@pytest.mark.benchmark
async def test_performance_generate_chapter(benchmark, chapter_generation_service):
    """测试章节生成性能"""
    async def operation():
        return await chapter_generation_service.generate_chapter(
            project_id="proj-123",
            chapter_spec=sample_spec
        )

    result = await benchmark(operation)
    assert result["metadata"]["generationTime"] < 30000  # 30秒
```

---

## 1.6 Mock 数据

### 数据生成器

```python
import pytest
from faker import Faker

fake = Faker('zh_CN')

@pytest.fixture
def sample_chapter_spec():
    """生成示例章节规格"""
    return {
        "id": "spec-" + fake.uuid4(),
        "chapterNumber": 100,
        "title": "突破筑基",
        "plotGoals": ["主角突破境界"],
        "mainConflict": "主角与心魔的斗争",
        "contentRequirements": {
            "wordCount": {"target": 3000, "min": 2700, "max": 3300},
            "keyEvents": [],
            "sceneLocations": [],
            "involvedCharacters": []
        },
        "foreshadowingInstructions": [],
        "constraints": {
            "tone": "紧张刺激",
            "pacing": "normal"
        }
    }

@pytest.fixture
def sample_chapter():
    """生成示例章节"""
    return {
        "id": "ch-" + fake.uuid4(),
        "projectId": "proj-123",
        "chapterNumber": 100,
        "title": "突破筑基",
        "content": "炼心塔内，灵气缭绕..." + "\n" * 100,
        "metadata": {
            "emotions": ["紧张"],
            "conflicts": ["内心挣扎"],
            "foreshadowing": {"plant": [], "resolve": []},
            "wordCount": 2987,
            "generationTime": 4500
        },
        "citations": [],
        "version": 1,
        "status": "draft"
    }

@pytest.fixture
def published_chapter():
    """生成已发布章节"""
    chapter = sample_chapter()
    chapter["status"] = "published"
    return chapter
```

---

## 1.7 测试执行

```bash
# 运行所有测试
pytest tests/modules/chapter_generation/

# 运行单元测试
pytest tests/modules/chapter_generation/unit/

# 运行集成测试
pytest tests/modules/chapter_generation/integration/

# 运行E2E测试
pytest tests/modules/chapter_generation/e2e/

# 生成覆盖率报告
pytest tests/modules/chapter_generation/ --cov=src/modules/chapter_generation --cov-report=html
```

---

## 1.8 测试报告

### 预期测试结果

| 项目 | 目标结果 | 实际结果 | 状态 |
|------|----------|----------|------|
| 单元测试 | 通过率 ≥ 95% | _____ | ⏳ |
| 集成测试 | 通过率 ≥ 90% | _____ | ⏳ |
| E2E测试 | 通过率 = 100% | _____ | ⏳ |
| 代码覆盖率 | ≥ 85% | _____ | ⏳ |
| 性能测试 | 所有指标达标 | _____ | ⏳ |
