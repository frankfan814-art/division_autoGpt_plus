# 08 测试与验收

> 测试策略与指标参考 SRS 与各模块 tests.md。

---

## 1. 测试分层

| 层级 | 目标 | 示例 | 覆盖率目标 |
|---|---|---|---|
| 单元测试 | 核心算法正确性 | 伏笔状态机、事实合并、规则引擎 | ≥ 80% |
| 集成测试 | 模块协作与数据流 | M12 → M13 → M14 → M10 | 关键路径 100% |
| 回归测试 | 迭代稳定性 | 历史章节一致性、API 兼容 | ≥ 70% |
| 负载测试 | 性能与吞吐 | 并行流水线压力、LLM 并发 | - |
| E2E 测试 | 端到端业务流程 | 从创建项目到章节审核通过 | 核心场景覆盖 |

### 1.1 测试金字塔

```
          /\
         /E2E\          ~10 个端到端场景
        /------\
       / 集成测试 \      ~50 个集成用例
      /----------\
     /  单元测试   \     ~500+ 个单元用例
    /--------------\
```

---

## 2. 关键验收指标

| 指标 | 目标 | 说明 |
|------|------|------|
| 章节一致性冲突率 | < 1% | 无 critical 级冲突 |
| 平均重写次数 | ≤ 1 | 重写上限 3 次 |
| 单章生成耗时 P95 | ≤ 3 分钟 | 含 Stage1+Stage2+PostProcess |
| 单章成本 | < $0.5 | LLM token 费用 |
| 生成成功率 | ≥ 95% | 含自动重试 |
| 系统可用性 | ≥ 99.5% | - |

指标定义详见 [docs/SRS/07-Evaluation-Definition.md](../SRS/07-Evaluation-Definition.md)。

---

## 3. 测试框架与工具

### 3.1 后端

| 工具 | 用途 | 版本 |
|------|------|------|
| pytest | 单元/集成测试运行器 | 8.0+ |
| pytest-asyncio | async 测试支持 | 0.23+ |
| pytest-cov | 覆盖率统计 | 4.0+ |
| pytest-benchmark | 性能基准测试 | 4.0+ |
| httpx | API 集成测试客户端 | 0.27+ |
| factory_boy | 测试数据工厂 | 3.3+ |
| respx | httpx mock | 0.21+ |

### 3.2 前端

| 工具 | 用途 | 版本 |
|------|------|------|
| Vitest | 单元/集成测试 | 1.0+ |
| Playwright | E2E 测试 | 1.40+ |
| @testing-library/react | 组件测试 | 14+ |
| MSW | API Mock | 2.0+ |

### 3.3 执行命令

```bash
# 后端 - 全量测试
pytest

# 后端 - 含覆盖率
pytest --cov=src --cov-report=html

# 后端 - 单模块
pytest tests/modules/chapter_generation/

# 后端 - 单用例
pytest tests/modules/chapter_spec/test_xxx.py -k "case_name"

# 后端 - 基准测试
pytest -k benchmark --benchmark-only

# 前端 - 单元测试
pnpm test

# 前端 - E2E
pnpm test:e2e
```

---

## 4. 测试数据策略

### 4.1 数据分层

| 层级 | 数据来源 | 说明 |
|------|----------|------|
| 单元测试 | factory_boy 生成 | 不依赖外部服务 |
| 集成测试 | fixtures + test DB | 使用内存 SQLite 或测试 PostgreSQL |
| E2E 测试 | seed 脚本预填充 | 完整项目数据 |

### 4.2 LLM Mock 策略

- 单元测试：使用固定 JSON 文件作为 LLM 响应 mock
- 集成测试：可配置 mock/真实 LLM（通过环境变量 `TEST_USE_REAL_LLM`）
- E2E 测试：使用真实 LLM（低频执行，CI 中可选跳过）

---

## 5. 模块级测试入口

每个模块均提供 tests.md，定义了该模块的测试用例与覆盖目标：

| 模块 | 测试文档 | 单元用例数 | 集成场景数 |
|------|----------|-----------|-----------|
| M01 项目定位 | [tests.md](../modules/M01-project-positioning/tests.md) | ~30 | ~5 |
| M02 故事母题 | [tests.md](../modules/M02-story-theme/tests.md) | ~30 | ~5 |
| M03 世界规则 | [tests.md](../modules/M03-world-rules/tests.md) | ~30 | ~5 |
| M04 修炼体系 | [tests.md](../modules/M04-cultivation-system/tests.md) | ~30 | ~5 |
| M05 金手指 | [tests.md](../modules/M05-golden-finger/tests.md) | ~30 | ~5 |
| M06 功法法宝 | [tests.md](../modules/M06-artifacts/tests.md) | ~30 | ~5 |
| M07 势力结构 | [tests.md](../modules/M07-faction/tests.md) | ~30 | ~5 |
| M08 时间轴 | [tests.md](../modules/M08-timeline/tests.md) | ~50 | ~10 |
| M09 分卷结构 | [tests.md](../modules/M09-volume-structure/tests.md) | ~60 | ~15 |
| M09a 整体大纲 | [tests.md](../modules/M09a-overall-outline/tests.md) | ~20 | ~5 |
| M10 人物状态 | [tests.md](../modules/M10-character-state/tests.md) | ~30 | ~8 |
| M11 伏笔系统 | [tests.md](../modules/M11-foreshadowing/tests.md) | ~30 | ~8 |
| M12 章节规格 | [tests.md](../modules/M12-chapter-spec/tests.md) | ~50 | ~10 |
| M13 章节生成 | [tests.md](../modules/M13-chapter-generation/tests.md) | ~40 | ~10 |
| M14 质量审核 | [tests.md](../modules/M14-quality-review/tests.md) | ~40 | ~10 |
| M15 CLI 工具 | [tests.md](../modules/M15-cli-tool/tests.md) | ~80 | ~20 |

---

## 6. 质量回归策略

### 6.1 里程碑回归

- 每 100 章进行一次里程碑校验（全量一致性检查）
- 对高冲突章节进行二次审核与回归
- 输出"跨 100 章冲突报告"

### 6.2 CI 回归

- PR 合并前必须通过：单元测试 + 核心集成测试
- 每日定时：全量集成测试 + 覆盖率统计
- 每周定时：E2E 测试 + 性能基准

### 6.3 回归触发条件

| 事件 | 触发测试 |
|------|----------|
| PR / MR | 单元 + 核心集成 |
| 合入主分支 | 全量集成 + 覆盖率 |
| 版本发布前 | E2E + 性能 + 一致性 |
| 生产故障修复 | 对应模块全量 + 回归 |

---

## 7. 性能测试策略

### 7.1 基准测试

| 场景 | 指标 | 阈值 |
|------|------|------|
| 单章生成（Stage1+2） | P95 延迟 | ≤ 3 分钟 |
| 规则引擎校验 | P95 延迟 | ≤ 500ms |
| RAG 检索（L3 冷检索） | P95 延迟 | ≤ 2s |
| 事实库回写 | P95 延迟 | ≤ 200ms |

### 7.2 并发测试

- 并行度 depth=1/3/5 对比
- 不同模型组合成本对比
- 冷检索触发频率对比
- 目标：3 条流水线并行下生成成功率 ≥ 95%

### 7.3 稳定性测试

- 连续生成 100 章不中断
- 内存泄漏检测（连续运行 24h）
- 数据库连接池耗尽恢复

---

## 8. 测试目录结构（规划）

```
tests/
├── conftest.py              # 全局 fixtures
├── factories/               # 测试数据工厂
│   ├── chapter.py
│   ├── character.py
│   └── project.py
├── mocks/                   # LLM/外部服务 mock
│   ├── llm_responses/
│   └── mock_clients.py
├── modules/                 # 按模块组织
│   ├── project_positioning/
│   │   ├── unit/
│   │   └── integration/
│   ├── chapter_spec/
│   │   ├── unit/
│   │   └── integration/
│   ├── chapter_generation/
│   │   ├── unit/
│   │   └── integration/
│   ├── quality_review/
│   │   ├── unit/
│   │   └── integration/
│   └── ...
├── api/                     # API 集成测试
│   ├── test_projects.py
│   ├── test_engines.py
│   └── test_tasks.py
├── e2e/                     # 端到端测试
│   ├── test_full_pipeline.py
│   └── test_chapter_lifecycle.py
└── benchmarks/              # 性能基准
    ├── bench_generation.py
    └── bench_retrieval.py
```
