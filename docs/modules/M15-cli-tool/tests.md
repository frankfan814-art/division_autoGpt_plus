# M15 - CLI 工具 - 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        5个端到端测试
      /------\
     /  集成  \      20个集成测试
    /----------\
   /   单元测试  \   80+个单元测试
  /--------------\
```

---

## 1.2 单元测试

### 覆盖目标

| 领域 | 覆盖率目标 | 说明 |
|------|-----------|------|
| 命令解析 | ≥ 95% | 参数解析与校验 |
| 退出码 | 100% | 各异常映射 |
| dry-run | ≥ 90% | 不触发真实任务 |

### 核心用例

#### test_parse_run_options
```python
async def test_parse_run_options(cli):
    result = cli.parse(["run", "--module", "M02", "--input", "in.json", "--project-id", "proj-1"])
    assert result.module_id == "M02"
```

#### test_invalid_args_exit_code
```python
async def test_invalid_args_exit_code(cli):
    code = cli.run(["run", "--module", "M02"])  # 缺少input
    assert code == 2
```

#### test_dry_run_no_task_created
```python
async def test_dry_run_no_task_created(cli, mock_gateway):
    cli.run(["run", "--module", "M02", "--input", "in.json", "--project-id", "proj-1", "--dry-run"])
    mock_gateway.assert_not_called()
```

### 用例清单

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 命令解析 | P0 | ✅ |
| TC02 | 参数校验 | P0 | ✅ |
| TC03 | 退出码映射 | P0 | ✅ |
| TC04 | dry-run 行为 | P1 | ✅ |

---

## 1.3 集成测试

### 场景

| 场景ID | 场景描述 | 预期结果 |
|--------|----------|----------|
| IT01 | run + status + logs | 可查询任务与日志 |
| IT02 | retry / cancel | 状态变化正确 |
| IT03 | metrics / export | 返回指标与导出任务 |

---

## 1.4 端到端测试

- E2E01：触发 M02 → 查询状态 → 获取日志 → 导出质量报告
- E2E02：重试失败任务并成功
