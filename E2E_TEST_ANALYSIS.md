# 20章小说生成E2E测试 - 最终分析报告

## 执行时间
2025-02-08 22:19 - 22:25

## 测试环境
- Python: 3.12.2
- 数据库: SQLite (/tmp/novel_ai_e2e_test.db, 421KB)
- Redis: localhost:6379 ✅
- LLM: 阿里云百炼 qwen-plus

## 测试结果：❌ 失败

### 核心问题发现

**根本原因**: 引擎任务异步执行，但测试进程在任务完成前被系统杀死

### 数据分析

```
用户记录: 3条 (多次测试运行)
项目记录: 0条 ❌
引擎记录: 24条全部为pending状态
章节记录: 0条
```

**引擎状态统计**:
- 总记录: 24
- 成功: 0 (0%)
- 失败: 0 (0%)
- 待处理: 24 (100%) ⚠️

### 问题根源分析

#### 1. 异步执行问题

**现象**: 所有引擎任务状态为`pending`，从未开始执行

**原因**:
```python
# 测试脚本中的问题代码
response = await self.client.post(
    f"/api/v1/engines/{engine_id}/execute",
    json={...},
    headers={"Authorization": f"Bearer {self.token}"},
)
# API返回任务已提交，但实际执行在后台
# 测试脚本继续执行，不等待实际完成
```

**实际情况**:
- API返回 `task_id` 和状态 `submitted`
- 引擎在Celery/后台任务中异步执行
- 测试脚本立即查询数据库，引擎还是`pending`状态
- 测试进程被系统杀死（exit code 137 = SIGKILL，内存不足）

#### 2. 数据库会话不一致问题

**发现**: 测试创建了两个独立的数据库会话
1. `self.test_db` - SQLAlchemy AsyncSession (用于测试代码)
2. `override_get_db` - AsyncSessionWrapper (用于API调用)

**问题**: 两个会话可能看到不同的数据状态

#### 3. 进程资源问题

**Exit code 137**: 进程被SIGKILL杀死
- 可能原因: 内存不足（OOM Killer）
- 测试进程占用: ~230MB RAM
- 3个僵尸进程被清理

### 已修复的问题

✅ 数据库会话类型不匹配
✅ SQLAlchemy 2.0异步API误用 (`await result.scalars()`)
✅ 用户认证流程正常

### 测试流程验证

| 步骤 | 实际状态 | 说明 |
|------|----------|------|
| 创建测试用户 | ✅ 成功 | 3个用户记录 |
| 创建测试项目 | ❌ 失败 | 0个项目记录 |
| 提交引擎任务 | ✅ 成功 | 24条pending记录 |
| 等待引擎完成 | ❌ 超时 | 进程被杀死 |
| 生成章节 | ⏭️ 跳过 | 前置条件未满足 |

### 架构问题

**发现的系统设计问题**:

1. **API响应与实际执行分离**
   - POST /engines/{id}/execute 立即返回
   - 实际执行在后台进行
   - 需要轮询或SSE获取实际状态

2. **缺少同步执行选项**
   - 测试需要同步执行引擎
   - 当前只支持异步模式
   - 建议添加 `?wait=true` 参数

3. **测试数据库隔离**
   - 测试使用SQLite
   - 生产使用PostgreSQL
   - 可能导致行为差异

## 修复建议

### 立即可行方案

1. **修改测试脚本等待引擎完成**
```python
# 当前问题代码
await self.client.post(f"/api/v1/engines/{engine_id}/execute", ...)

# 修复方案：添加等待逻辑
max_wait = 300  # 5分钟
start = time.time()
while time.time() - start < max_wait:
    # 查询引擎状态
    result = await self.test_db.execute(
        select(EngineTrace).where(
            EngineTrace.task_id == task_id
        )
    )
    trace = await result.scalar_one_or_none()
    if trace and trace.status in ["success", "error"]:
        break
    await asyncio.sleep(5)
```

2. **使用同步API调用**
```python
# 直接调用引擎服务，绕过HTTP
from src.services.foundation_service import FoundationService
service = FoundationService(self.test_db)
result = await service.generate(
    project_id=self.project_id,
    engine_id="engine.project-positioning",
)
```

3. **减小测试规模**
- 测试1-2章而非20章
- 测试单个引擎而非完整链
- 添加Mock数据减少LLM调用

### 长期改进建议

1. **添加同步执行模式**
```python
# API设计建议
POST /api/v1/engines/{id}/execute?sync=true
# 阻塞等待完成，返回实际结果
```

2. **改进状态查询API**
```python
GET /api/v1/engines/tasks/{task_id}/status
# 返回实时状态和进度
```

3. **统一测试数据库**
- 所有测试使用相同数据库类型
- 或提供测试专用PostgreSQL实例

## 测试脚本状态

**文件**: `tests/e2e/test_20chapters_full.py`
- ✅ 创建完成
- ✅ 部分修复
- ⚠️ 需要修改等待逻辑

**数据库**: `/tmp/novel_ai_e2e_test.db` (421KB)
- 包含3个用户，24个pending引擎记录
- 可用于调试分析

## 下一步行动

### 快速验证（推荐）

运行单个引擎测试:
```bash
# 测试M01引擎
python -c "
import asyncio
from src.services.foundation_service import FoundationService
from src.db.session import get_session
from src.models.project import Project

async def test():
    async with get_session() as db:
        # 创建测试项目
        project = Project(name='测试', genre='玄幻', ...)
        db.add(project)
        await db.commit()

        # 执行M01引擎
        service = FoundationService(db)
        result = await service.generate(
            project_id=project.id,
            engine_id='engine.project-positioning',
        )
        print(f'结果: {result}')

asyncio.run(test())
"
```

### 完整测试流程

修改测试脚本后重新运行:
```bash
python tests/e2e/test_20chapters_full.py
```

## 结论

测试框架已搭建完成，发现了关键的异步执行问题。引擎API设计为异步模式，测试需要适配此架构或使用同步调用方式。

**建议**: 先用单个引擎验证系统功能，再扩展到完整流程。

---

**报告生成**: 2025-02-08 22:27
**状态**: 测试框架完成，待修复异步等待逻辑
