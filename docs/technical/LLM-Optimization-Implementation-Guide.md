# LLM 集成优化实施指南

**版本**: 1.0
**日期**: 2026-02-09
**状态**: 待实施

---

## 实施概览

本指南提供了 LLM 集成优化的分步实施说明。优化分为 4 个阶段，预计需要 **5-7 天**完成。

### 预期成果

| 指标 | 优化前 | 优化后 | 改进 |
|------|--------|--------|------|
| Token 估算准确率 | ~60% | >95% | +58% |
| 单章成本 | 0.50 元 | 0.35 元 | -30% |
| 成本控制覆盖率 | 0% | 100% | +100% |
| Prompt 模板一致性 | ~50% | 100% | +100% |

---

## Phase 1: 核心修复（优先级 P0）

### 1.1 安装依赖

```bash
# 安装 Qwen tokenizer 依赖
uv pip install "transformers>=4.35.0" "tokenizers>=0.15.0" "accelerate>=0.25.0"

# 验证安装
python -c "from transformers import AutoTokenizer; print('OK')"
```

**预计时间**: 10 分钟

### 1.2 部署新文件

以下文件已创建，无需修改：

```
src/utils/token_counter.py          # Token 计数器
src/services/budget_controller.py   # 预算控制器
src/engines/parameter_config.py     # 引擎参数配置
tests/unit/test_token_counter.py    # 单元测试
scripts/check_prompt_versions.py    # 模板检查脚本
```

**验证**:
```bash
# 运行单元测试
pytest tests/unit/test_token_counter.py -v

# 检查模板版本
python scripts/check_prompt_versions.py
```

**预计时间**: 30 分钟

### 1.3 集成到 LLMClient

修改 `src/services/llm_client.py`，添加成本控制参数：

```python
async def chat(
    self,
    messages: list[dict[str, str]],
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    # ... 其他参数 ...
    project_id: str | None = None,        # 新增
    engine_id: str | None = None,         # 新增
    budget_check: bool = True,            # 新增
) -> LLMResponse:
```

**修改要点**:
1. 在 `_chat_with_retry` 前添加预算检查
2. 在 `_do_chat` 后添加成本记录
3. 导入 `get_budget_controller` 和 `BudgetExceededError`

**预计时间**: 1.5 小时

### 1.4 更新异常处理

已添加 `BudgetExceededError` 到 `src/core/exceptions.py`。

**验证**:
```python
# 测试异常
from src.core.exceptions import BudgetExceededError

raise BudgetExceededError(
    "超出预算",
    current_cost=105.0,
    budget_limit=100.0
)
```

**预计时间**: 15 分钟

### 1.5 集成测试

```bash
# 运行相关测试
pytest tests/unit/test_token_counter.py -v
pytest tests/integration/test_engine_integration.py -k "llm" -v
```

**预计时间**: 1 小时

**Phase 1 总计**: ~4 小时

---

## Phase 2: 模板优化（优先级 P0）

### 2.1 统一变量命名

**标准变量映射表**：

| 用途 | 标准变量名 | 需要修改的模板 |
|------|------------|----------------|
| 项目 ID | `project_id` | 全部 |
| 章节号 | `chapter_number` | M13, M14 |
| 章节标题 | `chapter_title` | M13 |
| 目标字数 | `word_target` | M13 |
| 角色状态 | `character_states` | M13, M10 |
| 章节规格 | `chapter_spec` | M13 |
| 世界设定 | `world_overview` | 全部 |
| 修炼体系 | `cultivation_system` | M04, M13 |

**修改步骤**：

1. 运行检查脚本识别问题模板：
```bash
python scripts/check_prompt_versions.py
```

2. 对每个问题模板：
   - 统一变量名为 `snake_case`
   - 添加版本注释头部
   - 统一输出格式

**预计时间**: 6 小时

### 2.2 统一输出格式

**标准格式**：
```json
{
  "version": "1.0",
  "engine_id": "{{ engine_id }}",
  "timestamp": "{{ timestamp }}",
  "data": {
    // 具体任务数据
  }
}
```

**需要修改的模板**：
- `src/prompts/generation/m13_stage1_outline.jinja2`
- `src/prompts/generation/m13_stage2_content.jinja2`
- `src/prompts/planning/m09a_overall_outline.jinja2`

**预计时间**: 4 小时

### 2.3 添加版本管理

在每个模板头部添加：

```jinja2
{#
  模板名称: [名称]
  版本: 1.0.0
  最后更新: 2026-02-09
  引擎: [engine_id]
  输出格式: JSON v1.0
#}
```

**预计时间**: 2 小时

**Phase 2 总计**: ~12 小时

---

## Phase 3: 动态调参（优先级 P1）

### 3.1 集成参数配置

修改 `src/engines/base.py` 的 `execute` 方法：

```python
async def execute(self, task: EngineTask) -> EngineResult:
    # 获取引擎配置
    from src.engines.parameter_config import get_engine_config

    engine_config = get_engine_config(self.engine_id)
    if engine_config:
        model = engine_config.model
        temperature = engine_config.temperature
        max_tokens = engine_config.max_tokens
        top_p = engine_config.top_p
    else:
        # 使用默认值
        ...
```

**预计时间**: 2 小时

### 3.2 测试参数配置

```bash
# 测试参数配置
pytest tests/unit/test_engines.py -k "parameter" -v
```

**预计时间**: 2 小时

**Phase 3 总计**: ~4 小时

---

## Phase 4: 监控和验证（持续）

### 4.1 成本监控

添加 Prometheus 指标：

```python
# src/monitoring/metrics.py（添加）

from prometheus_client import Counter, Histogram, Gauge

# LLM 成本指标
llm_cost_total = Counter(
    'llm_cost_total',
    'Total LLM cost',
    ['project_id', 'engine_id', 'model', 'tier']
)

llm_tokens_total = Counter(
    'llm_tokens_total',
    'Total LLM tokens',
    ['project_id', 'engine_id', 'model', 'type']  # type: input/output
)

llm_requests_total = Counter(
    'llm_requests_total',
    'Total LLM requests',
    ['project_id', 'engine_id', 'model', 'status']
)
```

**预计时间**: 4 小时

### 4.2 告警规则

更新 `monitoring/alerts/novel-ai-alerts.yml`：

```yaml
groups:
  - name: llm_costs
    rules:
      - alert: HighChapterCost
        expr: llm_cost_per_chapter > 0.5
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "单章成本过高"

      - alert: BudgetExceeded
        expr: project_daily_cost > budget_limit
        labels:
          severity: critical
```

**预计时间**: 2 小时

**Phase 4 总计**: ~6 小时

---

## 验证清单

### 功能验证

- [ ] Token 计数准确率 > 95%
- [ ] 预算控制器正常工作
- [ ] 模型降级机制触发正确
- [ ] 成本记录正常写入
- [ ] 所有引擎使用参数配置
- [ ] Prompt 模板版本一致

### 性能验证

- [ ] 单章生成成本 < 0.35 元
- [ ] Token 估算耗时 < 50ms
- [ ] 预算检查耗时 < 100ms
- [ ] 无内存泄漏

### 质量验证

- [ ] 生成内容质量未下降
- [ ] A/B 测试通过
- [ ] 用户反馈正面

---

## 回滚计划

如果出现问题，按以下步骤回滚：

1. **禁用新功能**:
```bash
# .env
ENABLE_COST_CONTROL=false
ENABLE_DYNAMIC_PARAMETERS=false
TOKEN_COUNTER_METHOD=tiktoken
```

2. **回退代码**:
```bash
git revert <commit-hash>
```

3. **重启服务**:
```bash
docker compose restart backend
```

---

## 故障排查

### 问题 1: Qwen tokenizer 加载失败

**症状**:
```
Qwen tokenizer 初始化失败: ...
```

**解决方案**:
```bash
# 手动下载 tokenizer
python -c "from transformers import AutoTokenizer; AutoTokenizer.from_pretrained('Qwen/Qwen2.5-7B-Instruct')"

# 或使用 tiktoken fallback
export TOKEN_COUNTER_METHOD=tiktoken
```

### 问题 2: 预算控制器误判

**症状**: 预算充足但被阻止

**解决方案**:
```bash
# 临时提高预算
export COST_BUDGET_DAILY=200.0

# 或禁用检查
export ENABLE_COST_CONTROL=false
```

### 问题 3: 成本记录丢失

**症状**: Redis 中无成本数据

**解决方案**:
```bash
# 检查 Redis 连接
redis-cli ping

# 检查日志
docker compose logs backend | grep "成本记录"
```

---

## 后续优化

### 短期（1-2 周）

1. **A/B 测试框架**
   - 对比不同参数配置
   - 自动选择最优参数

2. **成本预测模型**
   - 基于历史数据预测
   - 动态调整预算

### 中期（1-2 月）

1. **智能降级策略**
   - 根据任务重要性决定是否降级
   - 预测降级对质量的影响

2. **Token 压缩**
   - 优化 Prompt 结构
   - 减少 token 使用量

### 长期（3-6 月）

1. **多模型混合**
   - 不同引擎使用不同模型
   - 成本/质量最优平衡

2. **自优化系统**
   - 根据反馈自动调参
   - 持续降低成本

---

## 附录

### A. 环境变量清单

```bash
# 成本控制
COST_BUDGET_PER_CHAPTER=0.35  # 单章预算
COST_BUDGET_DAILY=100.0        # 日预算
COST_ALERT_THRESHOLD=0.8       # 预警阈值

# Token 计数
TOKEN_COUNTER_METHOD=qwen      # qwen/tiktoken/fallback
TOKENIZER_CACHE_DIR=/tmp/qwen_tokenizer

# 动态调参
ENABLE_DYNAMIC_PARAMETERS=true
ENABLE_COST_CONTROL=true
```

### B. 监控指标

| 指标 | 类型 | 标签 |
|------|------|------|
| llm_cost_total | Counter | project_id, engine_id, model, tier |
| llm_tokens_total | Counter | project_id, engine_id, model, type |
| llm_requests_total | Counter | project_id, engine_id, model, status |
| llm_request_duration | Histogram | project_id, engine_id, model |
| budget_usage_ratio | Gauge | project_id |

### C. 联系方式

如有问题，请联系：
- 技术负责人: [待定]
- 文档维护: Claude Code
- 问题追踪: GitHub Issues
