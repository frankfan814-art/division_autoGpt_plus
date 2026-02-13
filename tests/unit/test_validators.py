"""Validators 模块单元测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.validators import (
    Conflict,
    ConflictSeverity,
    ConflictType,
    EntityMention,
    EntityExtractor,
    HardValidator,
    ConsistencyChecker,
    Fact,
    FactType,
    FactStore,
    ConsistencyCheckResult,
)


class TestConflict:
    """Conflict 数据类测试。"""

    def test_create_conflict(self):
        """测试创建冲突记录。"""
        conflict = Conflict(
            rule="CR-001",
            type=ConflictType.REALM_REGRESSION,
            severity=ConflictSeverity.CRITICAL,
            description="境界倒退",
            entity_name="张三",
            suggested_fix="修正境界",
        )

        assert conflict.rule == "CR-001"
        assert conflict.type == ConflictType.REALM_REGRESSION
        assert conflict.severity == ConflictSeverity.CRITICAL
        assert conflict.entity_name == "张三"
        assert conflict.suggested_fix == "修正境界"

    def test_conflict_to_dict(self):
        """测试冲突转换为字典。"""
        conflict = Conflict(
            rule="CR-001",
            type=ConflictType.REALM_REGRESSION,
            severity=ConflictSeverity.CRITICAL,
            description="境界倒退",
        )

        result = conflict.to_dict()

        assert result["rule"] == "CR-001"
        assert result["type"] == "realm_regression"
        assert result["severity"] == "critical"
        assert result["description"] == "境界倒退"


class TestEntityMention:
    """EntityMention 数据类测试。"""

    def test_create_entity_mention(self):
        """测试创建实体提及。"""
        mention = EntityMention(
            name="张三",
            type="character",
            realm_mentioned="金丹期",
            techniques_used=["火球术", "护盾术"],
            context="张三施展火球术",
            line_number=10,
        )

        assert mention.name == "张三"
        assert mention.type == "character"
        assert mention.realm_mentioned == "金丹期"
        assert mention.techniques_used == ["火球术", "护盾术"]


class TestEntityExtractor:
    """EntityExtractor 测试。"""

    @pytest.fixture
    def extractor(self):
        """创建实体提取器实例。"""
        return EntityExtractor()

    @pytest.mark.asyncio
    async def test_extract_characters(self, extractor):
        """测试提取角色提及。"""
        text = """
        张三正在修炼，突然突破到了筑基期。
        李四看到了这一幕，非常惊讶。
        张三又施展了火球术。
        """

        entities = await extractor.extract(
            text,
            known_characters=["张三", "李四"],
            known_items=[],
        )

        # EntityExtractor 为每次提及创建单独的条目
        # 张三在文本中出现两次，李四出现一次，共3个条目
        assert len(entities.characters) == 3
        assert any(c.name == "张三" for c in entities.characters)
        assert any(c.name == "李四" for c in entities.characters)
        # 至少有一个提及包含境界信息
        assert any(c.realm_mentioned == "筑基期" for c in entities.characters)

    def test_extract_techniques_used(self, extractor):
        """测试提取功法使用。"""
        text = "张三施展火球术攻击敌人，又使用了护盾术防御。"

        techniques = extractor._extract_techniques_used(text, "张三")

        # _extract_techniques_used 返回的是完整短语
        # 使用"施展"模式能匹配到火球术
        assert any("火球术" in tech for tech in techniques), f"Expected '火球术' in {techniques}"

    def test_check_breakthrough_context(self):
        """测试检测突破上下文（HardValidator 的方法）。"""
        validator = HardValidator()
        text = "张三修炼已久，今日终于突破成功，踏入了金丹期！"

        has_breakthrough = validator._check_breakthrough_context(text, "张三")

        assert has_breakthrough is True

    def test_no_breakthrough_context(self):
        """测试无突破上下文（HardValidator 的方法）。"""
        validator = HardValidator()
        text = "张三正在修炼金丹期功法。"

        has_breakthrough = validator._check_breakthrough_context(text, "张三")

        assert has_breakthrough is False


class TestHardValidator:
    """HardValidator 测试。"""

    @pytest.fixture
    def validator(self):
        """创建验证器实例。"""
        return HardValidator()

    @pytest.fixture
    def mock_session(self):
        """创建模拟数据库会话。"""
        session = AsyncMock()
        # execute 返回一个 Mock 结果，fetchone() 是同步方法
        mock_result = MagicMock()
        mock_result.fetchone.return_value = None
        session.execute.return_value = mock_result
        return session

    @pytest.mark.asyncio
    async def test_check_realm_consistency_no_conflict(self, validator, mock_session):
        """测试境界一致性检查 - 无冲突。"""
        # 模拟数据库返回当前境界（与文本一致）- 使用批量查询格式 fetchall
        mock_result = MagicMock()
        # fetchall 返回 [(name, realm, sub_realm), ...]
        mock_result.fetchall.return_value = [("张三", "金丹期", "初期")]
        mock_session.execute.return_value = mock_result

        entities = MagicMock()
        entities.characters = [
            EntityMention(name="张三", type="character", realm_mentioned="金丹期")
        ]

        conflicts = await validator._check_realm_consistency(
            entities, 1, "project_1", "张三突破到了金丹期", mock_session
        )

        assert len(conflicts) == 0

    @pytest.mark.asyncio
    async def test_check_realm_consistency_with_conflict(self, validator, mock_session):
        """测试境界一致性检查 - 有冲突。"""
        # 模拟数据库返回当前境界（与文本不一致）- 使用批量查询格式 fetchall
        mock_result = MagicMock()
        # fetchall 返回 [(name, realm, sub_realm), ...]
        mock_result.fetchall.return_value = [("张三", "金丹期", "初期")]
        mock_session.execute.return_value = mock_result

        entities = MagicMock()
        entities.characters = [
            EntityMention(name="张三", type="character", realm_mentioned="筑基期")
        ]

        conflicts = await validator._check_realm_consistency(
            entities, 1, "project_1", "张三是筑基期", mock_session
        )

        assert len(conflicts) == 1
        assert conflicts[0].rule == "CR-001"
        assert conflicts[0].severity == ConflictSeverity.CRITICAL

    @pytest.mark.asyncio
    async def test_check_realm_consistency_with_breakthrough(self, validator, mock_session):
        """测试境界一致性检查 - 有突破。"""
        # 模拟数据库返回当前境界 - 使用批量查询格式 fetchall
        mock_result = MagicMock()
        # fetchall 返回 [(name, realm, sub_realm), ...]
        mock_result.fetchall.return_value = [("张三", "金丹期", "初期")]
        mock_session.execute.return_value = mock_result

        entities = MagicMock()
        entities.characters = [
            EntityMention(name="张三", type="character", realm_mentioned="元婴期")
        ]

        # 包含突破关键词的文本
        text = "张三修炼已久，今日终于突破，踏入了元婴期！"

        conflicts = await validator._check_realm_consistency(
            entities, 1, "project_1", text, mock_session
        )

        # 有突破，应该没有冲突
        assert len(conflicts) == 0

    @pytest.mark.asyncio
    async def test_check_dead_characters(self, validator, mock_session):
        """测试死亡角色检查。"""
        # 批量查询格式：第一次调用返回角色状态，第二次调用返回复活设定检查
        # 第一次调用：fetchall 返回 [(name, health_status, last_appeared_chapter), ...]
        mock_result1 = MagicMock()
        mock_result1.fetchall.return_value = [("王五", "dead", 50)]

        # 第二次调用：fetchall 返回复活设定（空表示没有复活）
        mock_result2 = MagicMock()
        mock_result2.fetchall.return_value = []

        mock_session.execute.side_effect = [mock_result1, mock_result2]

        entities = MagicMock()
        entities.characters = [
            EntityMention(name="王五", type="character")
        ]

        conflicts = await validator._check_dead_characters(
            entities, 100, "project_1", mock_session
        )

        assert len(conflicts) == 1
        assert conflicts[0].rule == "CR-002"
        assert "死亡" in conflicts[0].description

    @pytest.mark.asyncio
    async def test_check_technique_ownership(self, validator, mock_session):
        """测试功法归属检查。"""
        # 批量查询格式：fetchall 返回 [(name, techniques), ...]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = [("张三", ["火球术", "水箭术"])]
        mock_session.execute.return_value = mock_result

        entities = MagicMock()
        entities.characters = [
            EntityMention(
                name="张三",
                type="character",
                techniques_used=["火球术", "雷击术"]  # 雷击术未学习
            )
        ]

        conflicts = await validator._check_technique_ownership(
            entities, 1, "project_1", mock_session
        )

        assert len(conflicts) == 1
        assert conflicts[0].rule == "CR-004"
        assert "雷击术" in conflicts[0].description

    @pytest.mark.asyncio
    async def test_check_item_consumption(self, validator, mock_session):
        """测试物品消耗检查。"""
        # 模拟物品已被消耗
        mock_session.execute.return_value.fetchone.return_value = (50, "丹药已消耗")

        entities = MagicMock()
        entities.items = [
            EntityMention(name="回血丹", type="item")
        ]

        conflicts = await validator._check_item_consumption(
            entities, 100, "project_1", mock_session
        )

        assert len(conflicts) == 1
        assert conflicts[0].rule == "CR-006"
        assert "消耗" in conflicts[0].description


class TestFact:
    """Fact 数据类测试。"""

    def test_create_fact(self):
        """测试创建事实。"""
        fact = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )

        assert fact.id == "fact_1"
        assert fact.type == FactType.CHARACTER_STATE
        assert fact.entities == ["张三"]
        assert fact.chapter == 1
        assert fact.is_active is True

    def test_fact_to_dict(self):
        """测试事实转换为字典。"""
        fact = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )

        result = fact.to_dict()

        assert result["id"] == "fact_1"
        assert result["type"] == "character_state"
        assert result["entities"] == ["张三"]
        assert result["chapter"] == 1


class TestFactStore:
    """FactStore 测试。"""

    @pytest.fixture
    def store(self):
        """创建事实库实例。"""
        return FactStore()

    def test_add_and_get_fact(self, store):
        """测试添加和获取事实。"""
        fact = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )

        store.add_fact(fact)
        retrieved = store.get_fact("fact_1")

        assert retrieved is not None
        assert retrieved.id == "fact_1"
        assert retrieved.content == "张三突破到金丹期"

    def test_get_related_facts(self, store):
        """测试获取相关事实。"""
        fact1 = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )
        fact2 = Fact(
            id="fact_2",
            type=FactType.CHARACTER_STATE,
            entities=["李四"],
            chapter=2,
            content="李四突破到筑基期",
        )
        fact3 = Fact(
            id="fact_3",
            type=FactType.ITEM_EVENT,
            entities=["张三"],
            chapter=3,
            content="张三获得宝剑",
        )

        store.add_fact(fact1)
        store.add_fact(fact2)
        store.add_fact(fact3)

        # 获取张三相关的所有事实
        query_fact = Fact(
            id="query",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=4,
            content="查询",
        )

        related = store.get_related_facts(query_fact, entity_name="张三")

        assert len(related) == 2
        assert all("张三" in f.entities for f in related)

    def test_search_facts(self, store):
        """测试搜索事实。"""
        fact1 = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )
        fact2 = Fact(
            id="fact_2",
            type=FactType.CHARACTER_STATE,
            entities=["李四"],
            chapter=2,
            content="李四突破到筑基期",
        )

        store.add_fact(fact1)
        store.add_fact(fact2)

        results = store.search("突破")

        assert len(results) == 2

    def test_deactivate_fact(self, store):
        """测试停用事实。"""
        fact = Fact(
            id="fact_1",
            type=FactType.CHARACTER_STATE,
            entities=["张三"],
            chapter=1,
            content="张三突破到金丹期",
        )

        store.add_fact(fact)
        store.deactivate("fact_1")

        retrieved = store.get_fact("fact_1")
        assert retrieved.is_active is False


class TestConsistencyChecker:
    """ConsistencyChecker 测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = AsyncMock()
        llm.chat = AsyncMock()
        return llm

    @pytest.fixture
    def checker(self, mock_llm):
        """创建一致性检查器实例。"""
        return ConsistencyChecker(llm_client=mock_llm)

    @pytest.mark.asyncio
    async def test_extract_facts_empty(self, checker, mock_llm):
        """测试提取事实 - 空结果。"""
        # 模拟 LLM 返回空事实列表
        mock_llm.chat.return_value = MagicMock(content='{"facts": []}')

        result = await checker._extract_facts("这是一段普通文本", chapter_number=1)

        assert isinstance(result, list)
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_extract_facts_with_content(self, checker, mock_llm):
        """测试提取事实 - 有内容。"""
        mock_llm.chat.return_value = MagicMock(
            content='''
        {
            "facts": [
                {
                    "type": "character_state",
                    "entities": ["张三"],
                    "content": "张三突破到金丹期",
                    "importance": "high"
                }
            ]
        }
        '''
        )

        result = await checker._extract_facts("张三修炼成功，突破了", chapter_number=1)

        assert len(result) == 1
        assert result[0].type == FactType.CHARACTER_STATE
        assert "张三" in result[0].entities

    @pytest.mark.asyncio
    async def test_parse_llm_response_valid_json(self, checker):
        """测试解析 LLM 响应 - 有效 JSON。"""
        response = '{"facts": []}'

        result = checker._parse_llm_response(response)

        assert "facts" in result
        assert result["facts"] == []

    @pytest.mark.asyncio
    async def test_parse_llm_response_with_code_block(self, checker):
        """测试解析 LLM 响应 - 带代码块。"""
        response = '''```json
        {"facts": []}
        ```'''

        result = checker._parse_llm_response(response)

        assert "facts" in result

    @pytest.mark.asyncio
    async def test_check_with_no_facts(self, checker, mock_llm):
        """测试一致性检查 - 无事实。"""
        # Mock 空事实提取
        mock_llm.chat.return_value = MagicMock(content='{"facts": []}')

        chapter_content = MagicMock()
        chapter_content.content = "普通文本"
        chapter_content.chapter_number = 1

        result = await checker.check(chapter_content, None)

        assert result.total_facts == 0
        assert result.conflict_rate == 0
        assert result.has_critical_conflict is False


class TestConsistencyCheckResult:
    """ConsistencyCheckResult 测试。"""

    def test_create_result(self):
        """测试创建检查结果。"""
        conflicts = [
            Conflict(
                rule="CR-001",
                type=ConflictType.REALM_REGRESSION,
                severity=ConflictSeverity.CRITICAL,
                description="境界倒退",
            )
        ]

        result = ConsistencyCheckResult(
            total_facts=10,
            conflicts=conflicts,
            conflict_rate=0.1,
            has_critical_conflict=True,
        )

        assert result.total_facts == 10
        assert len(result.conflicts) == 1
        assert result.conflict_rate == 0.1
        assert result.has_critical_conflict is True

    def test_result_to_dict(self):
        """测试结果转换为字典。"""
        conflicts = [
            Conflict(
                rule="CR-001",
                type=ConflictType.REALM_REGRESSION,
                severity=ConflictSeverity.CRITICAL,
                description="境界倒退",
            )
        ]

        result = ConsistencyCheckResult(
            total_facts=10,
            conflicts=conflicts,
            conflict_rate=0.1,
            has_critical_conflict=True,
            new_facts=[],
        )

        dict_result = result.to_dict()

        assert dict_result["total_facts"] == 10
        assert dict_result["conflict_rate"] == 0.1
        assert dict_result["has_critical_conflict"] is True
