# 20章小说生成E2E测试报告

## 测试概述

**测试时间**: 2025-02-08 22:23
**测试目标**: 验证完整的20章小说生成流程
**测试范围**: M01-M14引擎 + 批量章节生成

## 测试环境

- **Python版本**: 3.12.2
- **数据库**: SQLite (测试模式)
- **Redis**: 运行中 (localhost:6379)
- **LLM提供商**: 阿里云百炼 (qwen-plus)

## 测试结果

### ❌ 测试状态: 失败

测试在引擎执行阶段失败，未能完成20章生成。

### 发现的问题

#### 1. 引擎依赖链断裂

**问题描述**: 所有引擎（M02-M14）报告缺少依赖引擎的输出

```
ValueError: 缺少依赖引擎的输出: engine.project-positioning
```

**根本原因**: M01项目定位引擎（engine.project-positioning）未能成功执行或保存输出

**影响**:
- M01引擎失败导致整个依赖链断裂
- 后续所有引擎（M02-M14）无法执行
- 无法生成任何章节内容

#### 2. 数据库会话不一致

**问题描述**: 测试使用的AsyncSession与API依赖注入的AsyncSessionWrapper不兼容

**根本原因**:
- `tests/conftest.py`使用SQLAlchemy原生`AsyncSession`
- `src/api/dependencies.py`期望项目的`AsyncSessionWrapper`
- 两者方法签名不一致（如`scalar_one_or_none()`）

**已修复**: 通过修改测试脚本的`override_get_db`函数解决

#### 3. SQLAlchemy 2.0异步API使用错误

**问题描述**: 多处误用`await result.scalars()`

**错误代码**:
```python
traces = (await result.scalars()).all()  # 错误
```

**正确代码**:
```python
traces = result.scalars().all()  # 正确
```

**已修复**: 在测试脚本中更正

## 测试进度

| 步骤 | 状态 | 说明 |
|------|------|------|
| 0. 初始化测试环境 | ✅ 完成 | SQLite数据库创建成功 |
| 1. 创建测试用户 | ✅ 完成 | 用户创建并登录成功 |
| 2. 创建测试项目 | ✅ 完成 | 项目ID: 072ef4b2-2525-4d67-9a71-f113afcd9860 |
| 3. 执行基础设定引擎(M01-M07) | ❌ 失败 | 引擎任务已提交但M01执行失败 |
| 4. 执行规划引擎(M08-M12) | ❌ 失败 | 依赖M01-M07，无法执行 |
| 5. 等待引擎完成 | ❌ 失败 | 无引擎成功完成 |
| 6. 生成20章 | ⏭️ 跳过 | 前置条件未满足 |
| 7. 验证章节 | ⏭️ 跳过 | 前置条件未满足 |
| 8. 检查质量报告 | ⏭️ 跳过 | 前置条件未满足 |
| 9. 导出测试报告 | ✅ 完成 | 本报告 |
| 10. 清理环境 | ⏭️ 进行中 | - |

## 技术细节

### 引擎执行状态

| 引擎 | 任务ID | 状态 |
|------|--------|------|
| M01 项目定位 | f552d4b7-... | ❌ 失败（无输出保存） |
| M02 故事母题 | 752a9009-... | ❌ 依赖缺失 |
| M03 世界规则 | 45393137-... | ❌ 依赖缺失 |
| M04 修炼体系 | f7029caf-... | ❌ 依赖缺失 |
| M05 金手指 | 23a8c627-... | ❌ 依赖缺失 |
| M06 功法法宝 | 3da8accb-... | ❌ 依赖缺失 |
| M07 势力结构 | e4707817-... | ❌ 依赖缺失 |
| M08 时间轴 | 831a2e31-... | ❌ 依赖缺失 |
| M09 分卷结构 | 6490d087-... | ❌ 依赖缺失 |
| M10 人物状态 | 383efaf0-... | ❌ 依赖缺失 |
| M11 伏笔系统 | 8e84dc8a-... | ❌ 依赖缺失 |
| M12 章节规格 | 39a55946-... | ❌ 依赖缺失 |

### 错误堆栈

```
File "/Users/fanhailiang/Desktop/ai/division_autoGpt_plus/src/engines/base.py", line 97, in execute
  await self.validate_input(task)
File "/Users/fanhailiang/Desktop/ai/division_autoGpt_plus/src/engines/base.py", line 205, in validate_input
  raise ValueError(f"缺少依赖引擎的输出: {', '.join(missing)}")
ValueError: 缺少依赖引擎的输出: engine.project-positioning
```

## 修复建议

### 短期修复（用于测试）

1. **检查M01引擎执行逻辑**
   - 验证LLM API调用是否成功
   - 检查输出解析是否正确
   - 确认数据库保存逻辑

2. **添加详细的错误日志**
   - 在引擎执行的每个步骤添加日志
   - 记录LLM请求和响应
   - 记录数据库操作

3. **简化测试流程**
   - 先测试单个引擎（M01）
   - 验证单个引擎成功后再测试完整流程
   - 添加Mock数据避免LLM依赖

### 长期改进

1. **统一数据库会话管理**
   - 在整个项目中使用相同的会话类型
   - 更新`tests/conftest.py`使用`AsyncSessionWrapper`
   - 或者更新API层使用原生`AsyncSession`

2. **改进引擎依赖处理**
   - 添加更清晰的依赖检查错误消息
   - 提供依赖链可视化工具
   - 实现自动重试机制

3. **增强测试覆盖**
   - 添加单元测试覆盖每个引擎
   - 添加集成测试验证引擎协作
   - 添加性能测试验证响应时间

## 测试文件

- **测试脚本**: `tests/e2e/test_20chapters_full.py`
- **测试数据库**: `/tmp/novel_ai_e2e_test.db`
- **测试报告**: 本文件

## 下一步行动

1. 调查M01引擎失败的根本原因
2. 修复数据库会话不一致问题
3. 添加更详细的日志和错误处理
4. 重新运行测试

---

**报告生成时间**: 2025-02-08 22:25
**测试执行者**: Claude Code AI Assistant
