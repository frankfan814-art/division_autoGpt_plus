# 测试覆盖率提升计划

## 当前状态评估

### 测试覆盖率现状

| 模块 | 当前覆盖率 | 测试文件数 | 主要问题 |
|------|------------|------------|----------|
| M13-M14 生成层 | 0% | 1 (空文件) | 无实际测试实现 |
| API 层 | 40% | 8 | 缺少核心 API 测试 |
| 服务层 | 35% | 5 | 缺少流水线服务测试 |
| 引擎层 | 30% | 14 | 缺少集成测试 |
| 数据模型 | 60% | 2 | 覆盖较好 |

### 关键问题识别

1. **P0 - M13 集成测试缺失**：`test_generation_pipeline.py` 文件为空
2. **P0 - 核心 API 未测试**：章节管理、流水线 API 缺少测试
3. **P1 - 重写循环未验证**：核心业务逻辑未覆盖
4. **P1 - RAG 集成未测试**：向量检索功能未验证

## 4 周测试提升计划

### 第 1 周：M13 集成测试（P0）

**目标**：实现 M13-M14-M10 完整流水线测试

**任务清单**：
- [ ] Day 1-2：实现 MockLLMClient 和测试数据准备
- [ ] Day 3-4：实现端到端章节生成测试
- [ ] Day 5：实现重写循环测试
- [ ] Day 6-7：实现人物状态一致性测试

**验收标准**：
- `test_end_to_end_chapter_generation` 通过
- `test_m13_to_m14_to_m10_pipeline` 通过
- `test_rewrite_loop` 通过
- 覆盖率提升至 50%+

### 第 2 周：API 集成测试（P0）

**目标**：覆盖核心 API 端点

**任务清单**：
- [ ] Day 1-2：章节管理 API 测试
  - `GET /api/v1/chapters/projects/{project_id}`
  - `GET /api/v1/chapters/{chapter_id}`
  - `PUT /api/v1/chapters/{chapter_id}`
  - `DELETE /api/v1/chapters/{chapter_id}`
- [ ] Day 3-4：流水线 API 测试
  - `POST /api/v1/pipeline/chapters/generate`
  - `POST /api/v1/pipeline/chapters/batch-generate`
  - `GET /api/v1/pipeline/projects/{project_id}/status`
- [ ] Day 5-7：质量审核 API 测试

**验收标准**：
- 所有核心 API 端点有测试覆盖
- API 层覆盖率提升至 70%+

### 第 3 周：引擎单元测试（P1）

**目标**：补充规划层引擎测试

**任务清单**：
- [ ] Day 1-2：M08 时间线引擎测试
- [ ] Day 3-4：M09 分卷结构引擎测试
- [ ] Day 5-6：M12 章节规格引擎测试
- [ ] Day 7：补充基础设定引擎边界测试

**验收标准**：
- M08-M12 引擎有完整单元测试
- 引擎层覆盖率提升至 60%+

### 第 4 周：E2E 和性能测试（P1）

**目标**：端到端流程和性能验证

**任务清单**：
- [ ] Day 1-3：E2E 测试实现
  - 完整项目创建到章节生成流程
  - 多章节连续生成
  - 错误恢复机制
- [ ] Day 4-5：性能测试
  - 单章节生成时间
  - 批量生成性能
  - 并发生成测试
- [ ] Day 6-7：测试报告和 CI/CD 集成

**验收标准**：
- E2E 测试通过
- 性能指标达标
- CI/CD 集成完成

## 测试用例设计矩阵

### M13 生成流水线

| 场景 | 优先级 | 测试类型 | 状态 |
|------|--------|----------|------|
| 正常生成流程 | P0 | 集成测试 | 已实现 |
| 重写循环（1-3次） | P0 | 集成测试 | 已实现 |
| 人工复核触发 | P0 | 集成测试 | 已实现 |
| 人物状态更新 | P0 | 集成测试 | 已实现 |
| RAG 索引触发 | P1 | 集成测试 | 已实现 |
| 批量生成（10章） | P1 | 集成测试 | 待实现 |
| 并发生成（5章） | P1 | 性能测试 | 待实现 |
| LLM 调用失败 | P1 | 异常测试 | 待实现 |
| 数据库连接失败 | P2 | 异常测试 | 待实现 |

### API 测试

| 端点 | 方法 | 优先级 | 测试场景 | 状态 |
|------|------|--------|----------|------|
| `/chapters/projects/{id}` | GET | P0 | 分页、排序、过滤 | 待实现 |
| `/chapters/{id}` | GET | P0 | 正常、不存在章节 | 待实现 |
| `/chapters/{id}` | PUT | P0 | 更新内容、标题、状态 | 待实现 |
| `/chapters/{id}` | DELETE | P0 | 软删除、已删除 | 待实现 |
| `/chapters/{id}/versions` | GET | P1 | 版本历史、分页 | 待实现 |
| `/pipeline/chapters/generate` | POST | P0 | 正常生成、质量审核 | 已实现 |
| `/pipeline/chapters/batch-generate` | POST | P0 | 批量生成、任务状态 | 已实现 |
| `/pipeline/projects/{id}/status` | GET | P0 | 流水线状态 | 待实现 |

### 引擎单元测试

| 引擎 | 优先级 | 测试场景 | 状态 |
|------|--------|----------|------|
| M01 项目定位 | P2 | 输入验证、输出解析 | 已有 |
| M02 故事母题 | P2 | 输入验证、输出解析 | 已有 |
| M08 时间线 | P1 | 事件排序、冲突检测 | 待实现 |
| M09 分卷结构 | P1 | 章节分配、字数平衡 | 待实现 |
| M12 章节规格 | P1 | 规格生成、参数验证 | 待实现 |
| M13 章节生成 | P0 | 两阶段生成、后处理 | 已实现 |
| M14 质量审核 | P0 | 双轨校验、重写决策 | 已实现 |

## 测试基础设施

### 测试数据库配置

```python
# tests/conftest.py

@pytest.fixture(scope="session")
async def test_db():
    """创建测试数据库"""
    # 使用内存 SQLite 进行单元测试
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture(scope="session")
async def test_db_postgresql():
    """创建 PostgreSQL 测试数据库（集成测试）"""
    engine = create_async_engine(
        "postgresql+asyncpg://test:test@localhost/test_novel_ai"
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()
```

### Mock 服务配置

```python
# tests/mocks/llm_client.py

class MockLLMClient:
    """可配置的 Mock LLM 客户端"""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.call_history = []

    async def chat(self, messages, **kwargs):
        """根据配置返回响应"""
        self.call_history.append({"messages": messages, "kwargs": kwargs})

        # 根据提示词匹配返回预设响应
        return self._match_response(messages[-1]["content"])

    def _match_response(self, prompt: str) -> LLMResponse:
        """匹配提示词并返回相应响应"""
        for pattern, response in self.config.get("responses", {}).items():
            if pattern in prompt:
                return response

        # 默认响应
        return LLMResponse(
            content='{"data": {}}',
            model="mock-model",
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300,
        )
```

### 测试数据工厂

```python
# tests/factories/test_data.py

class TestDataFactory:
    """测试数据工厂"""

    @staticmethod
    def create_project(**overrides):
        """创建测试项目"""
        default = {
            "id": str(uuid4()),
            "name": "测试项目",
            "genre": "东方玄幻",
            "target_chapters": 2000,
            "target_words_per_chapter": 3000,
            "status": "draft",
        }
        default.update(overrides)
        return Project(**default)

    @staticmethod
    def create_chapter(project_id: str, chapter_number: int, **overrides):
        """创建测试章节"""
        default = {
            "id": str(uuid4()),
            "project_id": project_id,
            "chapter_number": chapter_number,
            "title": f"第{chapter_number}章",
            "content": "测试内容..." * 100,
            "word_count": 1000,
            "status": "completed",
        }
        default.update(overrides)
        return Chapter(**default)
```

## CI/CD 集成

### GitHub Actions 配置

```yaml
# .github/workflows/test.yml

name: Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  unit-tests:
    name: 单元测试
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: 设置 Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: 安装依赖
        run: |
          pip install -e ".[dev]"

      - name: 运行单元测试
        run: |
          pytest tests/unit/ -v --cov=src --cov-report=xml

      - name: 上传覆盖率
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml

  integration-tests:
    name: 集成测试
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_novel_ai
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432

      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v3

      - name: 设置 Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: 安装依赖
        run: |
          pip install -e ".[dev]"

      - name: 运行数据库迁移
        env:
          DATABASE_URL: postgresql+asyncpg://test:test@localhost:5432/test_novel_ai
        run: |
          alembic upgrade head

      - name: 运行集成测试
        env:
          DATABASE_URL: postgresql+asyncpg://test:test@localhost:5432/test_novel_ai
          REDIS_URL: redis://localhost:6379/0
        run: |
          pytest tests/integration/ -v

  e2e-tests:
    name: E2E 测试
    runs-on: ubuntu-latest
    needs: [unit-tests, integration-tests]
    steps:
      - uses: actions/checkout@v3

      - name: 设置 Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: 安装依赖
        run: |
          pip install -e ".[dev]"

      - name: 运行 E2E 测试
        run: |
          pytest tests/e2e/ -v --timeout=600

  quality-checks:
    name: 质量检查
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: 设置 Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: 安装依赖
        run: |
          pip install ruff mypy

      - name: 代码规范检查
        run: |
          ruff check src/

      - name: 类型检查
        run: |
          mypy src/
```

### 本地测试脚本

```bash
#!/bin/bash
# scripts/test.sh

set -e

echo "🧪 运行测试..."

# 激活虚拟环境
source .venv/bin/activate

# 运行单元测试
echo "📋 运行单元测试..."
pytest tests/unit/ -v --cov=src --cov-report=html

# 运行集成测试
echo "🔗 运行集成测试..."
pytest tests/integration/ -v

# 运行 E2E 测试
echo "🎯 运行 E2E 测试..."
pytest tests/e2e/ -v

# 打开覆盖率报告
open htmlcov/index.html

echo "✅ 测试完成！"
```

## 测试指标和报告

### 每周测试指标

| 指标 | 第1周 | 第2周 | 第3周 | 第4周 | 目标 |
|------|-------|-------|-------|-------|------|
| 测试覆盖率 | 50% | 65% | 75% | 80% | 80% |
| 测试用例数 | 100 | 200 | 300 | 400 | 400+ |
| 通过率 | 95% | 95% | 98% | 99% | 99%+ |
| 执行时间 | 5min | 8min | 10min | 12min | <15min |

### 测试报告模板

```markdown
# 测试报告 - Week N

## 测试执行摘要

- 测试日期：YYYY-MM-DD
- 测试人员：XXX
- 测试环境：开发环境
- 测试版本：v0.X.X

## 测试结果

- 总用例数：XXX
- 通过：XXX (XX%)
- 失败：XXX (XX%)
- 跳过：XXX (XX%)

## 覆盖率分析

| 模块 | 覆盖率 | 变化 |
|------|--------|------|
| M13-M14 | XX% | +XX% |
| API 层 | XX% | +XX% |
| 服务层 | XX% | +XX% |

## 失败用例分析

| 用例ID | 失败原因 | 严重程度 | 负责人 | 状态 |
|--------|----------|----------|--------|------|
| TC001 | XXX | 高 | XXX | 已修复 |

## 下周计划

1. XXX
2. XXX
3. XXX
```

## 风险和缓解措施

### 主要风险

1. **LLM 调用成本**
   - 风险：集成测试频繁调用 LLM 产生费用
   - 缓解：使用 Mock 客户端，仅在 E2E 测试中使用真实 LLM

2. **测试数据管理**
   - 风险：测试数据不足或不符合实际场景
   - 缓解：建立测试数据工厂，定期更新

3. **测试执行时间**
   - 风险：测试套件执行时间过长影响 CI/CD
   - 缓解：并行执行测试，使用测试分片

4. **测试维护成本**
   - 风险：代码变更导致大量测试失败
   - 缓解：使用稳定的 Mock 接口，隔离变化

## 长期改进计划

### 测试文化建设

1. **测试驱动开发（TDD）**
   - 新功能先写测试
   - 重构前确保测试覆盖
   - Bug 修复先写复现测试

2. **测试左移**
   - 设计阶段考虑可测试性
   - 代码评审检查测试覆盖
   - 持续完善测试用例

3. **质量门禁**
   - 合并前必须通过测试
   - 覆盖率下降时阻塞合并
   - 关键路径必须 100% 覆盖

### 工具和平台

1. **测试管理平台**
   - 用例管理：TestRail、云测平台
   - 缺陷跟踪：Jira、GitHub Issues
   - 测试报告：Allure Report

2. **自动化测试平台**
   - CI/CD 集成：GitHub Actions、GitLab CI
   - 测试环境管理：Docker Compose
   - 性能测试：Locust、K6

3. **监控和告警**
   - 测试执行监控
   - 覆盖率趋势跟踪
   - 失败告警通知
