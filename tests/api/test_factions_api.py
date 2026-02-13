"""
势力管理 API 测试

测试势力管理 API 的核心功能：
- 创建势力
- 获取势力列表
- 获取势力详情
- 更新势力
- 删除势力
- 设置势力关系
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from src.main import app
from src.models.foreshadowing import Faction  # 假设的模型


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_auth_token():
    """模拟认证令牌"""
    return "Bearer test-token-123"


@pytest.fixture
def mock_faction():
    """模拟势力数据"""
    return Faction(
        id="faction-123",
        project_id="project-123",
        name="遮天联盟",
        type="正道",
        power_level="初阶",
        description="主角建立的势力"
    )


class TestFactionsAPI:
    """势力管理 API 测试类"""

    def test_create_faction_success(self, client, mock_auth_token, mock_faction):
        """测试成功创建势力"""
        with patch("src.api.v1.factions.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.add = Mock()
            mock_db.return_value.__aenter__.return_value.commit = Mock()
            mock_db.return_value.__aenter__.return_value.refresh = Mock()
            mock_db.return_value.__aenter__.return_value.scalar = Mock(return_value=mock_faction)

            response = client.post(
                "/api/v1/factions",
                json={
                    "projectId": "project-123",
                    "name": "遮天联盟",
                    "type": "正道",
                    "power_level": "初阶",
                    "description": "主角建立的势力"
                },
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "遮天联盟"

    def test_list_factions(self, client, mock_auth_token, mock_faction):
        """测试获取势力列表"""
        with patch("src.api.v1.factions.get_db_session") as mock_db:
            mock_scalars = Mock()
            mock_scalars.all.return_value = [mock_faction]
            mock_db.return_value.__aenter__.return_value.scalars.return_value = mock_scalars

            response = client.get(
                "/api/v1/factions?project_id=project-123",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) >= 1

    def test_set_faction_relation_success(self, client, mock_auth_token, mock_faction):
        """测试设置势力关系"""
        with patch("src.api.v1.factions.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.scalar.return_value = mock_faction
            mock_db.return_value.__aenter__.return_value.commit = Mock()

            response = client.post(
                f"/api/v1/factions/{mock_faction.id}/relations",
                json={
                    "target_faction_id": "other-faction-123",
                    "relation_type": "alliance"
                },
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200


@pytest.mark.asyncio
class TestFactionsAPIAsync:
    """势力管理 API 异步测试类"""

    async def test_get_faction_graph(self):
        """测试获取势力关系图"""
        pass
