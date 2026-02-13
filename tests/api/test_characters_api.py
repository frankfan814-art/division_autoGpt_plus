"""
角色管理 API 测试

测试角色管理 API 的核心功能：
- 创建角色
- 获取角色列表
- 获取角色详情
- 更新角色
- 删除角色
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch

from src.main import app
from src.models.character import Character, CharacterType
from src.schemas.character import CharacterCreate, CharacterUpdate


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_auth_token():
    """模拟认证令牌"""
    return "Bearer test-token-123"


@pytest.fixture
def mock_character():
    """模拟角色数据"""
    return Character(
        id="char-123",
        project_id="project-123",
        name="叶凡",
        role=CharacterType.PROTAGONIST.value,
        description="荒古圣体拥有者",
        personality={"traits": ["坚毅", "善良"]},
        background="神秘出身"
    )


class TestCharactersAPI:
    """角色管理 API 测试类"""

    def test_create_character_success(self, client, mock_auth_token, mock_character):
        """测试成功创建角色"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.add = Mock()
            mock_db.return_value.__aenter__.return_value.commit = Mock()
            mock_db.return_value.__aenter__.return_value.refresh = Mock()
            mock_db.return_value.__aenter__.return_value.scalar = Mock(return_value=mock_character)

            response = client.post(
                "/api/v1/characters",
                json={
                    "projectId": "project-123",
                    "name": "叶凡",
                    "role": "protagonist",
                    "description": "荒古圣体拥有者",
                    "personality": ["坚毅", "善良"],
                    "background": "神秘出身"
                },
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "叶凡"
            assert data["type"] == "protagonist"

    def test_create_character_invalid_type(self, client, mock_auth_token):
        """测试创建角色 - 无效类型"""
        response = client.post(
            "/api/v1/characters",
            json={
                "projectId": "project-123",
                "name": "测试",
                "role": "invalid_type"
            },
            headers={"Authorization": mock_auth_token}
        )

        assert response.status_code == 422

    def test_create_character_missing_name(self, client, mock_auth_token):
        """测试创建角色 - 缺少名称"""
        response = client.post(
            "/api/v1/characters",
            json={
                "projectId": "project-123",
                "role": "protagonist"
            },
            headers={"Authorization": mock_auth_token}
        )

        assert response.status_code == 422

    def test_list_characters(self, client, mock_auth_token, mock_character):
        """测试获取角色列表"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_scalars = Mock()
            mock_scalars.all.return_value = [mock_character]
            mock_db.return_value.__aenter__.return_value.scalars.return_value = mock_scalars

            response = client.get(
                "/api/v1/characters?project_id=project-123",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) >= 1
            assert data[0]["name"] == "叶凡"

    def test_get_character_by_id(self, client, mock_auth_token, mock_character):
        """测试获取角色详情"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.scalar.return_value = mock_character

            response = client.get(
                f"/api/v1/characters/{mock_character.id}",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["id"] == "char-123"
            assert data["name"] == "叶凡"

    def test_get_character_not_found(self, client, mock_auth_token):
        """测试获取不存在的角色"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.scalar.return_value = None

            response = client.get(
                "/api/v1/characters/nonexistent",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 404

    def test_update_character_success(self, client, mock_auth_token, mock_character):
        """测试成功更新角色"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.scalar.return_value = mock_character
            mock_db.return_value.__aenter__.return_value.commit = Mock()
            mock_db.return_value.__aenter__.return_value.refresh = Mock()

            response = client.put(
                f"/api/v1/characters/{mock_character.id}",
                json={
                    "description": "更新后的描述"
                },
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200

    def test_delete_character_success(self, client, mock_auth_token, mock_character):
        """测试成功删除角色"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.scalar.return_value = mock_character
            mock_db.return_value.__aenter__.return_value.commit = Mock()

            response = client.delete(
                f"/api/v1/characters/{mock_character.id}",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            assert mock_character.deleted_at is not None

    def test_unauthorized_access(self, client, mock_character):
        """测试未授权访问"""
        response = client.get("/api/v1/characters/project-123")

        assert response.status_code == 401

    def test_list_characters_by_type(self, client, mock_auth_token, mock_character):
        """测试按类型筛选角色"""
        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_scalars = Mock()
            mock_scalars.all.return_value = [mock_character]
            mock_db.return_value.__aenter__.return_value.scalars.return_value = mock_scalars

            response = client.get(
                "/api/v1/characters?project_id=project-123&type=protagonist",
                headers={"Authorization": mock_auth_token}
            )

            assert response.status_code == 200
            data = response.json()
            assert all(c["type"] == "protagonist" for c in data)


@pytest.mark.asyncio
class TestCharactersAPIAsync:
    """角色管理 API 异步测试类"""

    async def test_batch_create_characters(self, client, mock_auth_token):
        """测试批量创建角色"""
        characters_data = [
            {
                "projectId": "project-123",
                "name": f"角色{i}",
                "role": "supporting"
            }
            for i in range(1, 6)
        ]

        with patch("src.api.v1.characters.get_db_session") as mock_db:
            mock_db.return_value.__aenter__.return_value.add = Mock()
            mock_db.return_value.__aenter__.return_value.commit = Mock()

            # 这里需要实现批量创建的 API 端点
            # 如果没有，可以跳过此测试
            pass
