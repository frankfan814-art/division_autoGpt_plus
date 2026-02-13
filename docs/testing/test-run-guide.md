# 测试覆盖率提升配置

## 运行特定测试

### 引擎层测试
```bash
# 运行所有引擎层测试
pytest tests/engines/unit/ -v --cov=src/engines --cov-report=term-missing

# 运行 BaseEngine 测试
pytest tests/engines/unit/test_base_engine.py -v

# 运行 M13 生成引擎测试
pytest tests/engines/unit/test_m13_generation.py -v

# 运行 M13 后处理器测试
pytest tests/engines/unit/test_m13_postprocessor.py -v

# 运行 M08/M12 规划引擎测试
pytest tests/engines/unit/test_m08_m12_planning.py -v
```

### 服务层测试
```bash
# 运行所有服务层测试
pytest tests/services/unit/ -v --cov=src/services --cov-report=term-missing

# 运行 Pipeline 服务测试
pytest tests/services/unit/test_pipeline_service.py -v

# 运行 EngineService 测试
pytest tests/services/unit/test_engine_service.py -v
```

### API 层测试
```bash
# 运行所有 API 层测试
pytest tests/api/unit/ -v --cov=src/api/v1 --cov-report=term-missing

# 运行 Tasks API 测试
pytest tests/api/unit/test_tasks_api.py -v

# 运行 Quality Review API 测试
pytest tests/api/unit/test_quality_review_api.py -v
```

### 性能基准测试
```bash
# 运行所有性能基准测试
pytest tests/performance/test_benchmarks.py --benchmark-only --benchmark-autosave

# 运行单个基准测试
pytest tests/performance/test_benchmarks.py::TestChapterGenerationBenchmarks::test_single_chapter_generation_full_pipeline --benchmark-only

# 运行性能目标验证
pytest tests/performance/test_benchmarks.py::TestPerformanceTargets -v
```

## 覆盖率报告

### 生成 HTML 报告
```bash
# 生成完整覆盖率报告
pytest --cov=src --cov-report=html --cov-report=term

# 仅针对引擎层
pytest --cov=src/engines --cov-report=html:htmlcov/engines

# 仅针对服务层
pytest --cov=src/services --cov-report=html:htmlcov/services

# 仅针对 API 层
pytest --cov=src/api/v1 --cov-report=html:htmlcov/api
```

### 查看覆盖率报告
```bash
# 在浏览器中打开
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

## CI/CD 集成

### GitHub Actions 配置示例

```yaml
name: Coverage Check

on: [push, pull_request]

jobs:
  coverage:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install -e ".[dev]"

    - name: Run tests with coverage
      run: |
        pytest --cov=src --cov-report=xml --cov-report=term

    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        files: ./coverage.xml
        fail_ci_if_error: false
```

## 测试配置

### pytest.ini 配置

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto

# 标记
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    benchmark: Performance benchmarks
    slow: Slow-running tests

# 覆盖率配置
[coverage:run]
source = src
omit =
    */tests/*
    */__pycache__/*
    */migrations/*
    */conftest.py

[coverage:report]
precision = 2
show_missing = True
skip_empty = True

exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
    raise NotImplementedError
    if __name__ == .__main__.:
    if TYPE_CHECKING:
    @abstractmethod
```

### requirements-dev.txt 更新

确保安装以下测试依赖：

```
# 测试框架
pytest==8.0.0
pytest-asyncio==0.23.0
pytest-cov==7.0.0
pytest-mock==3.12.0

# 性能测试
pytest-benchmark==4.0.0

# 覆盖率
coverage==7.4.0

# 其他测试工具
pytest-xdist==3.5.0  # 并行测试
pytest-timeout==2.2.0  # 超时控制
```

## 常用命令

### 查看当前覆盖率
```bash
pytest --cov=src --cov-report=term-missing | tail -20
```

### 识别低覆盖率文件
```bash
pytest --cov=src --cov-report=json > /dev/null && python -c "
import json
with open('coverage.json') as f:
    data = json.load(f)
files = [(f, d['summary']['percent_covered'])
         for f, d in data['files'].items()
         if 'src/' in f]
files.sort(key=lambda x: x[1])
for f, cov in files[:20]:
    print(f'{cov:5.1f}% {f}')
"
```

### 运行失败的测试
```bash
pytest --lf -v  # 仅运行上次失败的测试
```

### 并行运行测试（加速）
```bash
pytest -n auto  # 使用所有 CPU 核心
```

### 监控测试执行时间
```bash
pytest --durations=10  # 显示最慢的 10 个测试
```

## 持续改进

### 每周检查清单

- [ ] 运行完整测试套件
- [ ] 生成覆盖率报告
- [ ] 识别覆盖率下降的文件
- [ ] 为新功能添加测试
- [ ] 更新测试文档

### 覆盖率目标跟踪

| 日期 | 总覆盖率 | 引擎层 | 服务层 | API 层 |
|------|----------|--------|--------|--------|
| 2026-02-10 | 47.34% | 25% | 45% | 50% |
| 2026-02-17 | 目标: 55% | 目标: 35% | 目标: 52% | 目标: 55% |
| 2026-02-24 | 目标: 62% | 目标: 45% | 目标: 58% | 目标: 60% |
| 2026-03-03 | 目标: 68% | 目标: 52% | 目标: 62% | 目标: 65% |
| 2026-03-10 | 目标: 75% | 目标: 60% | 目标: 68% | 目标: 70% |
