# P0 问题修复实施指南

## 快速开始

### 1. 环境准备

```bash
# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
pip install -e ".[dev]"

# 验证环境
python -c "import src; print('环境正常')"
```

### 2. 备份现有代码

```bash
# 备份关键文件
cp src/services/llm_client.py src/services/llm_client.py.backup
cp src/services/pipeline.py src/services/pipeline.py.backup

# 查看备份
ls -la src/services/*.backup
```

### 3. 应用修复

```bash
# 应用 LLM 客户端修复
cp src/services/llm_client_fixed.py src/services/llm_client.py

# 验证新文件已存在
ls -la src/services/pipeline_parallel.py
ls -la src/schemas/engine_contracts.py
```

---

## 详细步骤

### 步骤 1: LLM 客户端修复

#### 1.1 理解修复内容

**文件**: `src/services/llm_client_fixed.py`

**核心修复**:
- 确保流式调用时 `stream=True` 参数正确传递
- 新增 `chat_stream()` 生成器方法
- 新增 `StreamChunk` 数据类
- 完善重试机制

#### 1.2 应用修复

```bash
# 直接替换
cp src/services/llm_client_fixed.py src/services/llm_client.py
```

#### 1.3 验证修复

```bash
# 运行 LLM 客户端测试
pytest tests/services/test_llm_client_stream.py -v

# 预期结果: 4 个测试通过
# ✅ test_chat_with_stream_parameter
# ✅ test_chat_stream_generator
# ✅ test_stream_with_retry
# ✅ test_stream_parameter_not_lost
```

#### 1.4 集成验证

```bash
# 启动开发服务器
python -m src.main

# 在另一个终端测试 SSE 连接
curl -N http://localhost:8000/api/v1/projects/test-project/chapters/1/stream

# 预期结果: 看到流式输出
```

---

### 步骤 2: 并行流水线部署

#### 2.1 理解架构

**文件**: `src/services/pipeline_parallel.py`

**核心特性**:
- 深度为 3 的流水线并行
- 依赖管理（章节 N 依赖 N-1）
- 并发控制（Semaphore）
- 错误隔离

#### 2.2 添加 API 端点

在 `src/api/v1/generation.py` 中添加:

```python
from src.services.pipeline_parallel import parallel_generate_chapters

@router.post("/projects/{project_id}/chapters/generate-parallel")
async def generate_chapters_parallel(
    project_id: str,
    start_chapter: int = Query(..., ge=1, description="起始章节"),
    end_chapter: int = Query(..., ge=1, description="结束章节"),
    pipeline_depth: int = Query(3, ge=1, le=5, description="流水线深度"),
    max_concurrent_llm: int = Query(5, ge=1, le=10, description="最大并发数"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """并行批量生成章节。"""
    results = await parallel_generate_chapters(
        db=db,
        project_id=project_id,
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        pipeline_depth=pipeline_depth,
        max_concurrent_llm=max_concurrent_llm,
    )
    return {
        "success": True,
        "data": results,
    }
```

#### 2.3 验证功能

```bash
# 运行测试
pytest tests/services/test_pipeline_parallel.py -v

# 预期结果: 8 个测试通过
# ✅ test_pipeline_initialization
# ✅ test_chapter_task_creation
# ✅ test_wait_for_stage
# ✅ test_run_with_semaphore
# ✅ test_concurrent_llm_limit
# ✅ test_error_isolation
# ✅ test_progress_callback
# ✅ test_parallel_generate_chapters_interface
```

#### 2.4 性能测试

```bash
# 创建测试脚本
cat > test_parallel_performance.py << 'EOF'
import asyncio
import time
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.pipeline_parallel import parallel_generate_chapters

async def test_performance():
    # 这里需要实际的数据库连接
    start = time.time()
    # 测试 10 个章节的并行生成
    # results = await parallel_generate_chapters(...)
    duration = time.time() - start
    print(f"耗时: {duration:.2f}秒")

asyncio.run(test_performance())
EOF

# 运行性能测试
python test_parallel_performance.py
```

---

### 步骤 3: 引擎契约集成

#### 3.1 理解契约系统

**文件**: `src/schemas/engine_contracts.py`

**覆盖范围**:
- M01-M14 全部 14 个引擎
- 每个引擎有专门的输出契约模型
- 提供统一的验证工具

#### 3.2 更新引擎基类

在 `src/engines/base.py` 的 `BaseEngine` 中添加:

```python
from src.schemas.engine_contracts import EngineOutputValidator, validate_engine_output

class BaseEngine(ABC):
    # ...

    def validate_contract(self, output: dict[str, Any]) -> ValidationResult:
        """验证引擎输出契约。"""
        return validate_engine_output(self.engine_id, output)

    async def execute(self, task: EngineTask) -> EngineResult:
        # ...
        # 4. 解析输出
        parsed = await self.parse_output(llm_response.content, task)

        # 5. 验证契约（新增）
        validation = self.validate_contract(parsed)
        if not validation.is_valid:
            logger.error(f"引擎输出契约验证失败: {validation.errors}")
            return EngineResult.failure_result(
                task_id=task_id,
                engine_id=self.engine_id,
                error=f"契约验证失败: {', '.join(validation.errors)}",
                metrics=metrics,
            )

        # 6. 后处理
        result = await self.post_process(parsed, task)
```

#### 3.3 验证契约

```bash
# 运行契约测试
pytest tests/schemas/test_engine_contracts.py -v

# 预期结果: 18 个测试通过
# ✅ TestM01Contract::test_valid_m01_output
# ✅ TestM01Contract::test_invalid_m01_output_missing_field
# ✅ TestM01Contract::test_m01_validator
# ✅ TestM02Contract::test_valid_m02_output
# ✅ TestM02Contract::test_invalid_story_tone
# ✅ ... (共 18 个测试)
```

---

## 部署方案

### 开发环境部署

```bash
# 1. 应用修复
cp src/services/llm_client_fixed.py src/services/llm_client.py

# 2. 运行测试
pytest tests/services/test_llm_client_stream.py -v
pytest tests/services/test_pipeline_parallel.py -v
pytest tests/schemas/test_engine_contracts.py -v

# 3. 启动服务
python -m src.main

# 4. 验证功能
# 访问 http://localhost:8000/docs
# 测试新的 API 端点
```

### 生产环境部署

```bash
# 1. 构建新镜像
docker-compose build backend

# 2. 停止旧服务
docker-compose stop backend

# 3. 启动新服务
docker-compose up -d backend

# 4. 查看日志
docker-compose logs -f backend

# 5. 健康检查
curl http://localhost:8000/health

# 6. 功能测试
# 使用测试项目验证功能正常
```

### 灰度发布（推荐）

```bash
# 1. 部署到测试环境
docker-compose -f docker-compose.test.yml up -d backend

# 2. 验证测试环境
# 运行完整测试套件

# 3. 部署到预生产环境
docker-compose -f docker-compose.staging.yml up -d backend

# 4. 监控指标
# 观察错误率、响应时间、并发数

# 5. 逐步扩大流量
# 10% -> 50% -> 100%

# 6. 全量发布
docker-compose up -d backend
```

---

## 验证检查清单

### 功能验证

- [ ] LLM 客户端流式输出正常
- [ ] SSE 实时进度显示正常
- [ ] 并行流水线生成章节正常
- [ ] 引擎输出契约验证正常
- [ ] 错误处理机制正常
- [ ] 重试机制工作正常

### 性能验证

- [ ] 单章生成耗时 ≤3 分钟
- [ ] 100 章并行生成耗时 ≤70 分钟
- [ ] API 响应时间 P95 <500ms
- [ ] SSE 延迟 <1 秒
- [ ] 并发控制正常工作

### 监控验证

- [ ] 日志正常输出
- [ ] 错误率 <1%
- [ ] 成本监控正常
- [ ] 性能指标正常

---

## 回滚方案

### 快速回滚

```bash
# 1. 停止服务
docker-compose stop backend

# 2. 恢复备份
cp src/services/llm_client.py.backup src/services/llm_client.py
cp src/services/pipeline.py.backup src/services/pipeline.py

# 3. 移除新文件
rm src/services/pipeline_parallel.py
rm src/schemas/engine_contracts.py

# 4. 重启服务
docker-compose start backend

# 5. 验证回滚
curl http://localhost:8000/health
```

### 数据库回滚

如果数据库有变更:

```bash
# 1. 查看迁移历史
alembic history

# 2. 回滚到指定版本
alembic downgrade <version>

# 3. 验证数据库
psql -U postgres -d novel_ai -c "\dt"
```

---

## 故障排查

### 常见问题

#### 1. LLM 客户端流式输出不工作

**症状**: SSE 连接成功但没有数据

**排查**:
```bash
# 检查日志
docker-compose logs backend | grep "stream"

# 检查配置
grep "stream" src/services/llm_client.py

# 测试 API
curl -N http://localhost:8000/api/v1/projects/test/chapters/1/stream
```

**解决**:
- 确认 `stream=True` 参数正确传递
- 检查 OpenAI 客户端版本
- 验证网络连接

#### 2. 并行流水线性能不提升

**症状**: 并行生成耗时和串行差不多

**排查**:
```bash
# 检查并发配置
grep "max_concurrent_llm" src/services/pipeline_parallel.py

# 检查数据库锁
psql -U postgres -d novel_ai -c "SELECT * FROM pg_stat_activity WHERE state = 'active'"

# 检查 LLM API 限流
grep "Rate limit" logs/backend.log
```

**解决**:
- 增加 `max_concurrent_llm` 参数
- 优化数据库查询
- 调整重试策略

#### 3. 引擎契约验证失败

**症状**: 引擎输出被拒绝

**排查**:
```bash
# 查看验证错误
grep "契约验证失败" logs/backend.log

# 测试契约
python -c "from src.schemas.engine_contracts import *; ..."

# 检查引擎输出格式
cat logs/backend.log | grep "engine_output"
```

**解决**:
- 检查引擎输出是否符合契约
- 更新契约定义
- 添加数据转换层

---

## 性能优化建议

### 1. 数据库优化

```sql
-- 添加索引
CREATE INDEX idx_chapter_project_number ON chapters(project_id, chapter_number);
CREATE INDEX idx_engine_trace_project_status ON engine_traces(project_id, status);

-- 优化查询
ANALYZE chapters;
ANALYZE engine_traces;
```

### 2. Redis 缓存

```python
# 缓存引擎输出
@lru_cache(maxsize=100)
async def get_engine_output(project_id: str, engine_id: str):
    # ...
```

### 3. 连接池配置

```python
# src/db/session.py
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,  # 增加连接池大小
    max_overflow=10,
    pool_pre_ping=True,
)
```

---

## 监控和告警

### 关键指标

1. **性能指标**
   - API 响应时间
   - 章节生成耗时
   - 并发任务数

2. **业务指标**
   - 章节生成成功率
   - 平均质量分数
   - 重写次数

3. **系统指标**
   - CPU 使用率
   - 内存使用率
   - 数据库连接数

### 告警规则

```yaml
# prometheus_alerts.yml
groups:
  - name: novel_ai
    rules:
      - alert: HighChapterGenerationTime
        expr: chapter_generation_duration_seconds > 180
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "章节生成耗时过高"

      - alert: HighErrorRate
        expr: error_rate > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "错误率过高"
```

---

## 支持和反馈

### 技术支持

- **文档**: `/docs/P0-SOLUTIONS.md`
- **代码审查**: 提交 PR 到主仓库
- **问题报告**: 创建 Issue

### 反馈渠道

- **技术讨论**: 团队技术群
- **Bug 报告**: Issue Tracker
- **功能建议**: 产品需求池

---

**文档版本**: 1.0
**最后更新**: 2025-01-09
**维护人**: 后端开发团队
