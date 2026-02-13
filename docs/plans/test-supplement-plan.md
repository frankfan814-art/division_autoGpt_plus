# 测试补充计划

## 概述

本文档规划了 AI 长篇玄幻小说创作系统的测试补充工作，旨在提高测试覆盖率，确保核心功能的稳定性和可靠性。

## 当前测试覆盖分析

### 已有测试

| 目录 | 测试内容 | 覆盖状态 |
|------|----------|----------|
| `tests/unit/` | 引擎、验证器、状态回写、Token计数 | 良好 |
| `tests/integration/` | API集成、引擎流水线、RAG集成 | 良好 |
| `tests/services/` | Pipeline并行、质量服务、LLM客户端、项目管理 | 部分覆盖 |
| `tests/api/` | 质量API、角色API、势力API、任务API | 部分覆盖 |
| `tests/modules/` | M01-M14 各模块引擎测试 | 良好 |
| `tests/monitoring/` | 成本追踪 | 基础覆盖 |
| `tests/rag/` | 事实衰减 | 基础覆盖 |

### 缺失的关键测试

1. **认证系统测试（高优先级）**
   - JWT Token 刷新流程
   - 权限控制（普通用户 vs 超级用户）
   - 账户锁定机制
   - API Key 认证完整流程
   - 登录失败处理

2. **服务层测试（高优先级）**
   - `GenerationPipeline` 核心流水线（已有部分覆盖，需补充）
   - `QualityScoringService` 完整评分逻辑
   - `RAGIndexService` 向量索引和检索
   - `BudgetController` 预算控制

3. **API 层测试（中优先级）**
   - 参数验证和边界条件
   - 限流中间件
   - 跨域处理
   - 错误响应格式

4. **引擎系统测试（中优先级）**
   - 并发执行
   - 失败重试
   - 引擎依赖管理
   - 输出验证

## 测试优先级

### P0 - 必须补充（安全相关）

1. **认证权限测试** `tests/api/test_auth_permissions.py`
   - Token 过期处理
   - 权限边界测试
   - 超级用户功能访问控制
   - 无效 Token 处理

2. **Pipeline 核心服务测试** `tests/services/test_pipeline_service.py`
   - M12→M13→M14→M10 完整流程
   - 重写循环逻辑
   - 错误恢复

### P1 - 应该补充（核心功能）

3. **RAG 服务测试** `tests/services/test_rag_service.py`
   - 向量索引
   - 相似度检索
   - 上下文构建

4. **预算控制测试** `tests/services/test_budget_controller.py`
   - 单章成本控制
   - 日预算限制
   - 超限处理

### P2 - 建议补充（提升质量）

5. **限流中间件测试** `tests/api/middleware/test_rate_limit.py`
   - 请求计数
   - 滑动窗口
   - IP 封禁

6. **错误处理测试** `tests/api/middleware/test_error_handler.py`
   - 异常捕获
   - 错误响应格式
   - 日志记录

## 测试模板

### 认证权限测试模板

```python
"""认证权限测试。"""

import pytest
from httpx import AsyncClient
from datetime import timedelta
from uuid import uuid4

from src.utils.security import create_access_token, get_password_hash
from src.models.user import User


@pytest.mark.api
class TestAuthPermissions:
    """认证权限测试类。"""

    @pytest.mark.asyncio
    async def test_access_protected_endpoint_without_token(
        self, client: AsyncClient
    ):
        """测试无 Token 访问受保护端点。"""
        response = await client.get("/api/v1/projects")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_access_protected_endpoint_with_expired_token(
        self, client: AsyncClient
    ):
        """测试过期 Token 访问受保护端点。"""
        # 创建已过期的 Token
        expired_token = create_access_token(
            {"sub": "testuser", "user_id": str(uuid4())},
            timedelta(seconds=-1)
        )
        response = await client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_superuser_access_admin_endpoint(
        self, client: AsyncClient, db_session
    ):
        """测试超级用户访问管理端点。"""
        # 创建超级用户
        admin = User(
            id=str(uuid4()),
            username="admin",
            email="admin@example.com",
            hashed_password=get_password_hash("admin123"),
            is_superuser=True,
        )
        db_session.add(admin)
        await db_session.commit()

        token = create_access_token(
            {"sub": admin.username, "user_id": str(admin.id)}
        )
        response = await client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_normal_user_cannot_access_admin_endpoint(
        self, client: AsyncClient, authenticated_user
    ):
        """测试普通用户无法访问管理端点。"""
        response = await client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {authenticated_user['token']}"}
        )
        assert response.status_code == 403
```

### Pipeline 服务测试模板

```python
"""Pipeline 服务测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from src.services.pipeline import GenerationPipeline, DualTrackValidationService


@pytest.mark.asyncio
class TestGenerationPipeline:
    """生成流水线测试。"""

    @pytest.fixture
    def mock_db(self):
        """模拟数据库。"""
        return AsyncMock()

    @pytest.fixture
    def pipeline(self, mock_db):
        """创建流水线实例。"""
        return GenerationPipeline(mock_db, "test-project-id")

    async def test_full_generation_flow(self, pipeline):
        """测试完整生成流程 M12→M13→M14→M10。"""
        with patch.object(pipeline, '_m12_chapter_spec') as mock_m12, \
             patch.object(pipeline, '_m13_generate_chapter') as mock_m13, \
             patch.object(pipeline, '_m14_quality_check') as mock_m14, \
             patch.object(pipeline, '_save_chapter') as mock_save:

            mock_m12.return_value = {"title": "第一章", "skeleton": []}
            mock_m13.return_value = ("章节内容", "trace-123")
            mock_m14.return_value = {
                "overall_score": 85,
                "is_passed": True,
                "needs_rewrite": False,
            }
            mock_save.return_value = MagicMock(id="chapter-1")

            result = await pipeline.generate_chapter(1)

            assert result["is_passed"]
            assert result["quality_score"] == 85

    async def test_rewrite_loop(self, pipeline):
        """测试重写循环逻辑。"""
        call_count = {"m13": 0}

        async def mock_m13(*args):
            call_count["m13"] += 1
            return (f"内容{call_count['m13']}", "trace-123")

        with patch.object(pipeline, '_m12_chapter_spec', return_value={}), \
             patch.object(pipeline, '_m13_generate_chapter', side_effect=mock_m13), \
             patch.object(pipeline, '_m14_quality_check') as mock_m14, \
             patch.object(pipeline, '_save_chapter', return_value=MagicMock()):

            # 第一次不通过，第二次通过
            mock_m14.side_effect = [
                {"overall_score": 50, "is_passed": False, "needs_rewrite": True},
                {"overall_score": 80, "is_passed": True, "needs_rewrite": False},
            ]

            result = await pipeline.generate_chapter(1)

            assert call_count["m13"] == 2  # 应该重写一次
            assert result["quality_score"] == 80
```

## 实施计划

### 第一阶段（第1周）

- [x] 分析现有测试覆盖
- [ ] 创建认证权限测试
- [ ] 补充 Pipeline 服务测试

### 第二阶段（第2周）

- [ ] RAG 服务测试
- [ ] 预算控制测试
- [ ] API 中间件测试

### 第三阶段（第3周）

- [ ] 引擎并发测试
- [ ] 性能基准测试
- [ ] 端到端测试补充

## 测试运行命令

```bash
# 运行所有测试
pytest

# 运行特定类型测试
pytest tests/api/ -m api
pytest tests/services/ -v
pytest tests/unit/ -v

# 带覆盖率报告
pytest --cov=src --cov-report=html --cov-report=term-missing

# 运行高优先级测试
pytest tests/api/test_auth_permissions.py tests/services/test_pipeline_service.py -v
```

## 测试覆盖率目标

| 模块 | 当前目标 | 最终目标 |
|------|----------|----------|
| 认证系统 | 60% | 90% |
| 核心服务 | 50% | 85% |
| API 端点 | 40% | 80% |
| 引擎系统 | 70% | 85% |
| RAG 系统 | 30% | 75% |

## 文档更新

测试补充完成后，需要更新以下文档：
- `docs/technical/08-Testing.md` - 更新测试策略
- `README.md` - 更新测试运行说明
- CI/CD 配置 - 添加覆盖率检查
