# AI 长篇玄幻小说创作系统 - 测试策略

## 1. 测试概述

### 1.1 测试目标

本测试策略旨在确保 AI 长篇玄幻小说创作系统的质量、稳定性和可靠性，特别关注：

- **生成质量**：确保生成的内容符合预期标准
- **系统稳定性**：确保长时间运行的可靠性
- **性能指标**：满足性能要求（P95 ≤ 3分钟/章）
- **一致性保证**：确保长期创作的内容连贯性

### 1.2 测试范围

| 层级 | 覆盖范围 | 测试类型 |
|------|----------|----------|
| 单元测试 | 各引擎、服务、工具类 | 单元测试 |
| 集成测试 | 引擎协作、API 集成、数据库交互 | 集成测试 |
| 端到端测试 | 完整业务流程（M01-M14） | E2E 测试 |
| 性能测试 | 生成耗时、并发、资源消耗 | 性能测试 |
| 质量测试 | 生成内容质量评估 | 质量测试 |

### 1.3 测试覆盖率目标

| 模块 | 当前覆盖率 | 目标覆盖率 | 优先级 |
|------|------------|-------------|--------|
| M13-M14 生成层 | 0% | 85% | P0 |
| API 层 | 40% | 80% | P0 |
| 服务层 | 35% | 75% | P1 |
| 引擎层 | 30% | 70% | P1 |
| 数据模型 | 60% | 80% | P2 |

## 2. 测试分层架构

### 2.1 单元测试

**目标**：验证单个函数、类的正确性

**覆盖重点**：
- 引擎核心逻辑（M01-M14）
- 服务类方法
- 工具函数
- 数据验证逻辑

**测试框架**：pytest + pytest-asyncio

**示例**：
```python
# tests/modules/m13_chapter_generation/unit/test_m13_engine.py
async def test_m13_stage1_generates_valid_outline():
    """测试 M13 Stage1 生成有效大纲"""
    engine = M13ChapterGenerationEngine(llm_client=mock_llm)
    task = create_mock_task()
    result = await engine._execute_stage1(task)
    assert result['data'].get('outline') is not None
    assert len(result['data']['outline']) > 0
```

### 2.2 集成测试

**目标**：验证多个模块协作的正确性

**覆盖重点**：
- M13 → M14 → M10 流水线
- API 与服务层交互
- 服务与数据层交互
- RAG 检索集成

**测试框架**：pytest + pytest-asyncio + 实际数据库（SQLite 或 PostgreSQL）

**示例**：
```python
# tests/modules/m13_chapter_generation/integration/test_generation_pipeline.py
async def test_m13_to_m14_to_m10_pipeline(db: AsyncSession, test_project: dict):
    """测试完整生成流水线"""
    # 1. 准备前置数据（M01-M12）
    await prepare_foundation_data(db, test_project['id'])

    # 2. 执行 M13 生成
    m13_result = await execute_m13_generation(db, test_project['id'], 1)

    # 3. 执行 M14 质量审核
    m14_result = await execute_m14_review(db, test_project['id'], m13_result)

    # 4. 执行 M10 状态回写
    await execute_m10_writeback(db, test_project['id'], m14_result)

    # 5. 验证结果
    chapter = await get_chapter(db, test_project['id'], 1)
    assert chapter.content is not None
    assert chapter.word_count > 0
```

### 2.3 端到端测试

**目标**：验证完整业务流程

**覆盖重点**：
- 从项目创建到章节生成的完整流程
- 多章节连续生成
- 重写循环机制
- 错误恢复机制

**测试框架**：pytest + pytest-asyncio

**示例**：
```python
# tests/e2e/test_full_generation_flow.py
async def test_full_project_to_chapter_flow():
    """测试从项目创建到章节生成的完整流程"""
    # 1. 创建项目
    project = await create_test_project()

    # 2. 执行 M01-M07 基础设定
    await execute_foundation_engines(project.id)

    # 3. 执行 M08-M12 规划
    await execute_planning_engines(project.id)

    # 4. 生成前 10 章
    for i in range(1, 11):
        chapter = await generate_chapter(project.id, i)
        assert chapter.status == 'completed'

    # 5. 验证质量报告
    reports = await get_quality_reports(project.id)
    assert len(reports) == 10
    assert all(r.is_passed for r in reports if r.needs_rewrite == 0)
```

## 3. 关键测试场景

### 3.1 M13 生成流水线测试

#### 场景 1：正常生成流程
```python
async def test_normal_generation_flow():
    """测试正常生成流程"""
    # 输入：有效的章节规格
    # 预期：成功生成章节内容
    # 验证：内容字数、结构、质量
```

#### 场景 2：重写循环
```python
async def test_rewrite_loop():
    """测试重写循环机制"""
    # 输入：首次生成的低质量内容
    # 预期：最多重写 3 次
    # 验证：重写次数、质量提升、最终决策
```

#### 场景 3：人工复核触发
```python
async def test_manual_review_trigger():
    """测试人工复核触发条件"""
    # 输入：重写 3 次仍未通过的内容
    # 预期：触发人工复核
    # 验证：状态标记、通知机制
```

#### 场景 4：人物状态一致性
```python
async def test_character_state_consistency():
    """测试人物状态一致性"""
    # 输入：初始人物状态
    # 预期：状态正确更新
    # 验证：属性变化、位置移动、技能获取
```

### 3.2 API 测试

#### 章节管理 API
- `GET /api/v1/chapters/projects/{project_id}` - 获取章节列表
- `GET /api/v1/chapters/{chapter_id}` - 获取章节详情
- `PUT /api/v1/chapters/{chapter_id}` - 更新章节
- `DELETE /api/v1/chapters/{chapter_id}` - 删除章节
- `GET /api/v1/chapters/{chapter_id}/versions` - 获取版本历史

#### 流水线 API
- `POST /api/v1/pipeline/chapters/generate` - 生成单章节
- `POST /api/v1/pipeline/chapters/batch-generate` - 批量生成
- `GET /api/v1/pipeline/projects/{project_id}/status` - 获取流水线状态
- `GET /api/v1/pipeline/batch/{task_id}` - 获取批量任务状态

### 3.3 性能测试

#### 单章节生成性能
```python
async def test_single_chapter_performance():
    """测试单章节生成性能"""
    start_time = time.time()
    result = await generate_chapter(project_id, 1)
    duration = time.time() - start_time

    # 验证：P95 ≤ 3 分钟
    assert duration <= 180, f"生成耗时 {duration}s 超过目标 180s"
```

#### 批量生成性能
```python
async def test_batch_generation_performance():
    """测试批量生成性能"""
    start_time = time.time()
    results = await batch_generate_chapters(project_id, 1, 10)
    total_duration = time.time() - start_time
    avg_duration = total_duration / 10

    # 验证：平均耗时 ≤ 3 分钟
    assert avg_duration <= 180
```

#### 并发生成性能
```python
async def test_concurrent_generation():
    """测试并发生成性能"""
    tasks = [generate_chapter(project_id, i) for i in range(1, 6)]
    results = await asyncio.gather(*tasks)

    # 验证：所有任务成功完成
    assert all(r.status == 'completed' for r in results)
```

## 4. 测试数据管理

### 4.1 测试数据策略

**单元测试**：使用 Mock 对象和固定数据
**集成测试**：使用测试数据库，每个测试独立事务
**E2E 测试**：使用完整的测试项目数据

### 4.2 测试数据准备

```python
# tests/conftest.py
@pytest.fixture
async def test_project_with_foundation(db):
    """准备包含完整基础设定的测试项目"""
    project = await create_test_project(db)

    # 执行 M01-M07
    for engine_id in FOUNDATION_ENGINES:
        await execute_engine(db, project.id, engine_id)

    return project

@pytest.fixture
async def test_project_with_planning(db):
    """准备包含完整规划的测试项目"""
    project = await test_project_with_foundation(db)

    # 执行 M08-M12
    for engine_id in PLANNING_ENGINES:
        await execute_engine(db, project.id, engine_id)

    return project
```

### 4.3 测试数据清理

```python
@pytest.fixture(autouse=True)
async def cleanup_test_data(db):
    """自动清理测试数据"""
    yield
    # 清理逻辑
    await db.rollback()
```

## 5. Mock 策略

### 5.1 LLM 客户端 Mock

```python
class MockLLMClient(LLMClient):
    """Mock LLM 客户端"""

    def __init__(self, responses: dict[str, str] | None = None):
        self.responses = responses or {}
        self.call_count = 0

    async def chat(self, messages, **kwargs):
        """模拟聊天响应"""
        self.call_count += 1
        prompt = messages[-1]['content']

        # 根据提示词返回预设响应
        if '骨架' in prompt or '大纲' in prompt:
            return self._get_stage1_response()
        elif '正文' in prompt or '内容' in prompt:
            return self._get_stage2_response()
        elif '质量' in prompt or '审核' in prompt:
            return self._get_quality_response()

        return self._get_default_response()

    def _get_stage1_response(self):
        """Stage1 响应"""
        return LLMResponse(
            content=json.dumps({
                "data": {
                    "title": "第一章：初入仙途",
                    "outline": [
                        {"section": "开篇", "content": "介绍主角", "words": 500},
                        {"section": "发展", "content": "触发机缘", "words": 1500},
                        {"section": "高潮", "content": "踏上仙途", "words": 1000},
                    ],
                    "key_characters": ["李青云"],
                    "key_locations": ["青云村", "青云宗"],
                }
            }),
            model="mock-model",
            prompt_tokens=1000,
            completion_tokens=500,
            total_tokens=1500,
        )

    def _get_stage2_response(self):
        """Stage2 响应"""
        content = """
        第一章 初入仙途

        李青云站在青云村的村口，望着远处的青云山，眼中满是向往。

        "听说青云宗正在招收弟子，我一定要去试试。"他握紧了拳头。

        就在这时，一道金光从天而降，直直落向李青云...

        （此处省略 3000 字正文）
        """

        return LLMResponse(
            content=json.dumps({
                "data": {
                    "content": content.strip(),
                    "word_count": len(content),
                    "characters_appeared": ["李青云"],
                    "locations_visited": ["青云村"],
                }
            }),
            model="mock-model",
            prompt_tokens=2000,
            completion_tokens=3000,
            total_tokens=5000,
        )

    def _get_quality_response(self):
        """质量审核响应"""
        return LLMResponse(
            content=json.dumps({
                "data": {
                    "overall_score": 85.0,
                    "dimension_scores": {
                        "plot": 85,
                        "character": 80,
                        "writing": 90,
                        "foreshadowing": 85,
                        "pacing": 85,
                    },
                    "issues": [],
                    "suggestions": ["建议加强环境描写"],
                    "is_passed": True,
                    "needs_rewrite": False,
                }
            }),
            model="mock-model",
            prompt_tokens=3000,
            completion_tokens=1000,
            total_tokens=4000,
        )

    def _get_default_response(self):
        """默认响应"""
        return LLMResponse(
            content='{"data": {}}',
            model="mock-model",
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300,
        )
```

### 5.2 Redis Mock

```python
class MockRedis:
    """Mock Redis 客户端"""

    def __init__(self):
        self._data = {}

    async def hset(self, key, field, value):
        if key not in self._data:
            self._data[key] = {}
        self._data[key][field] = value

    async def hgetall(self, key):
        return self._data.get(key, {})

    async def delete(self, *keys):
        for key in keys:
            self._data.pop(key, None)
```

### 5.3 RAG Mock

```python
class MockRAGService:
    """Mock RAG 服务"""

    async def search_facts(self, query: str, limit: int = 10):
        """模拟事实检索"""
        return [
            {
                "id": "fact-1",
                "content": "李青云是青云村的一名少年",
                "chapter": 1,
                "entities": ["李青云", "青云村"],
            }
        ]

    async def index_chapter(self, chapter_id: str, content: str):
        """模拟章节索引"""
        return True
```

## 6. 测试执行策略

### 6.1 本地开发测试

```bash
# 快速反馈（仅单元测试）
pytest tests/unit/ -v

# 模块测试
pytest tests/modules/m13_chapter_generation/ -v

# 完整测试
pytest -v
```

### 6.2 CI/CD 测试

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -e ".[dev]"

      - name: Run unit tests
        run: pytest tests/unit/ -v --cov=src --cov-report=xml

      - name: Run integration tests
        run: pytest tests/integration/ -v

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

### 6.3 性能测试

```bash
# 性能基准测试
pytest tests/performance/ -v --benchmark-only

# 生成性能报告
pytest tests/performance/ -v --benchmark-json=benchmark.json
```

## 7. 测试报告

### 7.1 覆盖率报告

```bash
# 生成 HTML 覆盖率报告
pytest --cov=src --cov-report=html

# 查看报告
open htmlcov/index.html
```

### 7.2 测试结果报告

```python
# tests/utils/reporter.py
class TestReporter:
    """测试报告生成器"""

    def generate_report(self, results: list[TestResult]):
        """生成测试报告"""
        report = {
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.passed),
                "failed": sum(1 for r in results if not r.passed),
                "skipped": sum(1 for r in results if r.skipped),
            },
            "coverage": self._get_coverage(),
            "performance": self._get_performance_stats(),
            "failures": [r for r in results if not r.passed],
        }

        return report
```

## 8. 持续改进

### 8.1 测试指标监控

- 测试覆盖率趋势
- 测试通过率
- 测试执行时间
- 缺陷发现率

### 8.2 测试维护

- 定期更新 Mock 数据
- 清理过时测试
- 优化慢速测试
- 补充边界场景

### 8.3 测试驱动开发

- 新功能先写测试
- 重构前确保测试覆盖
- Bug 修复先写复现测试
- 性能优化先写基准测试
