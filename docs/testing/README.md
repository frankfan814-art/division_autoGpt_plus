# 测试文档导航

欢迎来到 AI 长篇玄幻小说创作系统的测试文档中心。这里包含了完整的测试策略、实施指南和最佳实践。

## 📚 文档目录

### 核心文档

| 文档 | 描述 | 目标读者 |
|------|------|----------|
| [Test-Strategy.md](./Test-Strategy.md) | 完整的测试策略和方法论 | QA 工程师、开发人员 |
| [Test-Improvement-Plan.md](./Test-Improvement-Plan.md) | 4 周测试提升计划 | 项目经理、QA 团队 |
| [Test-Summary.md](./Test-Summary.md) | 当前测试状态总结 | 所有人员 |

## 🎯 测试快速入门

### 运行测试

```bash
# 运行所有测试
./scripts/test.sh --all

# 运行单元测试
./scripts/test.sh --unit

# 运行 M13 集成测试
./scripts/test.sh --m13

# 运行测试并生成覆盖率报告
./scripts/test.sh --all --coverage
```

### 使用 pytest 直接运行

```bash
# 运行特定测试文件
pytest tests/modules/m13_chapter_generation/integration/test_generation_pipeline.py -v

# 运行特定测试用例
pytest tests/modules/m13_chapter_generation/integration/test_generation_pipeline.py::TestChapterGenerationPipeline::test_end_to_end_chapter_generation -v

# 运行匹配名称的测试
pytest tests/ -k "rewrite" -v

# 带覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

## 📊 当前测试状态

### 覆盖率概览

| 模块 | 覆盖率 | 状态 | 趋势 |
|------|--------|------|------|
| M13-M14 生成层 | 0% → 50% (预期) | 🟡 | ⬆️ |
| API 层 | 40% → 70% (预期) | 🟡 | ⬆️ |
| 服务层 | 35% → 60% (预期) | 🟡 | ⬆️ |
| 引擎层 | 30% → 60% (预期) | 🟡 | ⬆️ |

### 测试用例统计

| 类型 | 当前 | 目标 | 状态 |
|------|------|------|------|
| 单元测试 | 47 | 150+ | 🟡 |
| 集成测试 | 8 | 80+ | 🟡 |
| E2E 测试 | 2 | 20+ | 🟡 |
| 性能测试 | 0 | 10+ | 🔴 |

## 🔧 测试工具和框架

### 核心工具

- **pytest** - 测试框架
- **pytest-asyncio** - 异步测试支持
- **pytest-cov** - 覆盖率工具
- **pytest-benchmark** - 性能基准测试
- **pytest-timeout** - 测试超时控制

### Mock 工具

- **unittest.mock** - Python 内置 Mock
- **pytest-mock** - pytest Mock 插件
- **faker** - 测试数据生成

### CI/CD 集成

- **GitHub Actions** - CI/CD 流程
- **Codecov** - 覆盖率跟踪

## 📖 测试指南

### 编写单元测试

```python
# tests/modules/m13_chapter_generation/unit/test_m13_engine.py
import pytest
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.asyncio
async def test_m13_stage1_generates_valid_outline(mock_llm):
    """测试 M13 Stage1 生成有效大纲"""
    # 准备
    engine = M13ChapterGenerationEngine(llm_client=mock_llm)
    task = create_mock_task()

    # 执行
    result = await engine._execute_stage1(task)

    # 验证
    assert result['data'].get('outline') is not None
    assert len(result['data']['outline']) > 0
```

### 编写集成测试

```python
# tests/modules/m13_chapter_generation/integration/test_generation_pipeline.py
@pytest.mark.integration
@pytest.mark.asyncio
async def test_end_to_end_chapter_generation(db, test_project, mock_llm):
    """测试端到端章节生成流程"""
    # 1. 准备测试数据
    # 2. 执行生成流程
    # 3. 验证结果
    assert chapter.content is not None
    assert chapter.word_count > 0
```

### 使用 Mock 数据

```python
# tests/conftest.py
@pytest.fixture
def mock_llm():
    """Mock LLM 客户端"""
    return MockLLMClient()

# 使用 Mock
async def test_with_mock(mock_llm):
    result = await mock_llm.chat(messages)
    assert result.content is not None
```

## 🚀 CI/CD 流程

### GitHub Actions 工作流

测试流程包含以下阶段：

1. **代码质量检查** - Ruff 和 MyPy
2. **单元测试** - 快速反馈
3. **集成测试** - 服务集成
4. **M13 流水线测试** - 核心业务验证
5. **E2E 测试** - 完整流程验证
6. **性能测试** - 基准测试（仅主分支）

### 本地预览 CI/CD

```bash
# 运行 CI 相同的测试流程
docker-compose up -d postgres redis
pytest tests/ -v --cov=src
```

## 📈 测试指标

### 关键指标

| 指标 | 当前 | 目标 | 状态 |
|------|------|------|------|
| 覆盖率 | 35% | 80% | 🟡 |
| 通过率 | 95% | 99% | 🟢 |
| 执行时间 | 5min | <15min | 🟢 |
| 缺陷发现率 | N/A | >80% | 🟡 |

### 每周指标跟踪

查看每周测试指标趋势，访问 [Test-Improvement-Plan.md](./Test-Improvement-Plan.md)。

## 🐛 测试问题排查

### 常见问题

**Q: 测试失败但本地通过？**
- 检查环境变量配置
- 确认数据库版本一致
- 查看依赖版本差异

**Q: Mock 不生效？**
- 确认 Mock 路径正确
- 检查 import 顺序
- 使用 patch 而非直接替换

**Q: 异步测试超时？**
- 增加超时时间：`@pytest.mark.timeout(300)`
- 检查死锁或无限等待
- 优化数据库查询

## 🤝 贡献指南

### 添加新测试

1. 确定测试类型（单元/集成/E2E）
2. 创建测试文件
3. 编写测试用例
4. 运行并验证
5. 提交 PR

### 测试规范

- 测试文件命名：`test_*.py`
- 测试类命名：`Test*`
- 测试函数命名：`test_*`
- 使用描述性名称
- 添加文档字符串

## 📞 联系方式

有问题或建议？请联系 QA 团队：

- 邮箱：qa@novel-ai.com
- Slack：#qa-testing
- Issue：[GitHub Issues](https://github.com/your-repo/issues)

---

最后更新：2026-02-09
