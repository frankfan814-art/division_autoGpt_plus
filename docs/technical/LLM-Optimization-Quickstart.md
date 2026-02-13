# LLM 集成优化 - 快速开始

**5 分钟上手指南**

---

## 1. 安装依赖（2 分钟）

```bash
# 方法 1: 使用可选依赖组（推荐）
uv pip install -e ".[llm-optimization]"

# 方法 2: 手动安装
uv pip install "transformers>=4.35.0" "tokenizers>=0.15.0" "accelerate>=0.25.0"
```

## 2. 验证安装（1 分钟）

```bash
# 测试 Qwen tokenizer
python -c "from src.utils.token_counter import get_token_counter; print('✅ Token 计数器 OK:', get_token_counter().get_method())"

# 预期输出: ✅ Token 计数器 OK: qwen
```

## 3. 运行测试（1 分钟）

```bash
# 单元测试
pytest tests/unit/test_token_counter.py -v

# 预期: 13-14 个测试通过
```

## 4. 检查模板（1 分钟）

```bash
# 检查 Prompt 模板版本
python scripts/check_prompt_versions.py

# 预期: 显示 18 个模板的状态报告
```

## 5. 启用成本控制（可选）

```bash
# 添加到 .env
echo "ENABLE_COST_CONTROL=true" >> .env
echo "COST_BUDGET_PER_CHAPTER=0.35" >> .env
echo "COST_BUDGET_DAILY=100.0" >> .env
```

---

## 下一步

- **详细了解**: 阅读 `docs/technical/LLM-Integration-Optimization.md`
- **实施优化**: 参考 `docs/technical/LLM-Optimization-Implementation-Guide.md`
- **查看报告**: 阅读 `LLM-OPTIMIZATION-REPORT.md`

---

## 快速参考

### Token 计数

```python
from src.utils.token_counter import get_token_counter

counter = get_token_counter()
tokens = counter.count_tokens("这是一段测试文本")
cost = counter.estimate_cost(1000, 1000, "qwen-plus")
```

### 预算检查

```python
from src.services.budget_controller import get_budget_controller

controller = get_budget_controller()
decision = await controller.pre_flight_check(
    messages=messages,
    model="qwen-plus",
    max_tokens=4096,
    project_id="proj-123",
    engine_id="engine.chapter-content",
)
# decision.action: PROCEED/WARN/DOWNGRADE/STOP
```

### 引擎参数

```python
from src.engines.parameter_config import get_engine_config

config = get_engine_config("engine.chapter-content")
# config.model, config.max_tokens, config.temperature, etc.
```
