"""硬校验规则引擎 - 基于数据库的确定性冲突检测。

该模块实现基于 SQL 的规则引擎，用于检测章节内容中的确定性冲突，
如境界倒退、死亡角色出现、功法未习得等。

设计原则：
- 能用 SQL 精确查的问题，绝不交给 LLM 判断
- 规则引擎抓住 80% 的 critical 冲突（数值型、状态型）
- 零幻觉，完全基于数据库事实进行判断
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, TYPE_CHECKING

from sqlalchemy import text, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import SessionLocal

if TYPE_CHECKING:
    from src.validators.consistency_checker import ConsistencyChecker, ConsistencyCheckResult

logger = logging.getLogger(__name__)


class ConflictSeverity(str, Enum):
    """冲突严重程度。

    - critical: 致命冲突，必须修复，否则阻塞发布
    - major: 重要冲突，强烈建议修复
    - minor: 次要冲突，可以忽略
    """

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class ConflictType(str, Enum):
    """冲突类型。

    硬校验覆盖的冲突类型：
    - realm_regression: 境界倒退
    - dead_character: 死亡角色出现
    - location_plausibility: 位置不合理
    - technique_ownership: 功法未习得
    - timeline_regression: 时间线倒退
    - item_consumption: 物品已消耗
    """

    REALM_REGRESSION = "realm_regression"
    DEAD_CHARACTER = "dead_character"
    LOCATION_PLAUSIBILITY = "location_plausibility"
    TECHNIQUE_OWNERSHIP = "technique_ownership"
    TIMELINE_REGRESSION = "timeline_regression"
    ITEM_CONSUMPTION = "item_consumption"


@dataclass
class Conflict:
    """冲突记录。

    Attributes:
        rule: 规则ID（如 CR-001）
        type: 冲突类型
        severity: 严重程度
        description: 冲突描述
        entity_name: 涉及的实体名称（角色、物品等）
        fact_id: 冲突的事实ID（如果有）
        suggested_fix: 修复建议
        chapter_number: 发现冲突的章节号
    """

    rule: str
    type: ConflictType
    severity: ConflictSeverity
    description: str
    entity_name: str | None = None
    fact_id: str | None = None
    suggested_fix: str | None = None
    chapter_number: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式。"""
        return {
            "rule": self.rule,
            "type": self.type.value,
            "severity": self.severity.value,
            "description": self.description,
            "entity_name": self.entity_name,
            "fact_id": self.fact_id,
            "suggested_fix": self.suggested_fix,
            "chapter_number": self.chapter_number,
            "metadata": self.metadata,
        }


@dataclass
class EntityMention:
    """实体提及记录。

    Attributes:
        name: 实体名称
        type: 实体类型（character、item、location、technique）
        realm_mentioned: 提及的境界（角色专属）
        techniques_used: 使用的功法列表（角色专属）
        context: 上下文片段
        line_number: 行号
    """

    name: str
    type: str
    realm_mentioned: str | None = None
    techniques_used: list[str] = field(default_factory=list)
    context: str = ""
    line_number: int = 0


@dataclass
class ExtractedEntities:
    """提取的实体集合。"""

    characters: list[EntityMention] = field(default_factory=list)
    items: list[EntityMention] = field(default_factory=list)
    locations: list[EntityMention] = field(default_factory=list)
    techniques: list[EntityMention] = field(default_factory=list)


class EntityExtractor:
    """实体提取器 - 从章节文本中提取实体提及。

    使用轻量级 NER 或正则表达式提取实体，避免使用主 LLM。
    """

    # 境界关键词模式
    REALM_PATTERNS = [
        r"(筑基期|金丹期|元婴期|化神期|炼虚期|合体期|大乘期|渡劫期)",
        r"(练气期|先天期|紫府期|元神期|炼虚期|合体期|大乘期)",
        r"(一品|二品|三品|四品|五品|六品|七品|八品|九品)",
    ]

    # 功法使用模式
    TECHNIQUE_PATTERNS = [
        r"施展[了]*([\u4e00-\u9fa5]{2,6})",
        r"使用[了]*([\u4e00-\u9fa5]{2,6})",
        r"运转[了]*([\u4e00-\u9fa5]{2,6})",
        r"催动[了]*([\u4e00-\u9fa5]{2,6})",
    ]

    # 突破关键词
    BREAKTHROUGH_KEYWORDS = ["突破", "晋升", "踏入", "迈入", "成功渡劫", "晋升至", "达到"]

    # 预编译正则表达式（类属性，所有实例共享）
    _REALM_REGEX = None
    _TECHNIQUE_REGEX = None
    _REALM_PATTERN_REGEXES = None

    def __init__(self) -> None:
        """初始化实体提取器。"""
        self._compile_patterns()

    @classmethod
    def _compile_patterns(cls) -> None:
        """预编译正则表达式（类方法，只编译一次）。"""
        if cls._REALM_REGEX is None:
            cls._REALM_REGEX = re.compile("|".join(cls.REALM_PATTERNS))
        if cls._TECHNIQUE_REGEX is None:
            cls._TECHNIQUE_REGEX = re.compile("|".join(cls.TECHNIQUE_PATTERNS))
        # 预编译每个境界模式用于上下文匹配
        if cls._REALM_PATTERN_REGEXES is None:
            cls._REALM_PATTERN_REGEXES = [re.compile(p) for p in cls.REALM_PATTERNS]

    @property
    def realm_regex(self):
        """获取预编译的境界正则表达式。"""
        return self._REALM_REGEX

    @property
    def technique_regex(self):
        """获取预编译的功法正则表达式。"""
        return self._TECHNIQUE_REGEX

    async def extract(
        self,
        chapter_text: str,
        known_characters: list[str] | None = None,
        known_items: list[str] | None = None,
    ) -> ExtractedEntities:
        """
        从章节文本中提取实体提及。

        Args:
            chapter_text: 章节文本
            known_characters: 已知角色名列表（用于匹配）
            known_items: 已知物品名列表（用于匹配）

        Returns:
            ExtractedEntities: 提取的实体集合
        """
        entities = ExtractedEntities()

        # 如果没有提供已知实体列表，使用简单模式匹配
        known_characters = known_characters or []
        known_items = known_items or []

        # 提取角色提及
        entities.characters = self._extract_characters(
            chapter_text, known_characters
        )

        # 提取物品提及
        entities.items = self._extract_items(chapter_text, known_items)

        # 提取功法使用
        for char in entities.characters:
            char.techniques_used = self._extract_techniques_used(
                chapter_text, char.name
            )

        return entities

    def _extract_characters(
        self, text: str, known_names: list[str]
    ) -> list[EntityMention]:
        """提取角色提及。"""
        mentions = []

        for name in known_names:
            if name not in text:
                continue

            # 查找所有提及位置
            for match in re.finditer(name, text):
                context_start = max(0, match.start() - 50)
                context_end = min(len(text), match.end() + 50)
                context = text[context_start:context_end]

                # 使用预编译的正则表达式检查是否提及境界
                realm = None
                for realm_regex in self._REALM_PATTERN_REGEXES:
                    realm_match = realm_regex.search(context)
                    if realm_match:
                        realm = realm_match.group(0)
                        break

                mentions.append(
                    EntityMention(
                        name=name,
                        type="character",
                        realm_mentioned=realm,
                        context=context,
                        line_number=text[:match.start()].count("\n") + 1,
                    )
                )

        return mentions

    def _extract_items(self, text: str, known_names: list[str]) -> list[EntityMention]:
        """提取物品提及。"""
        mentions = []

        for name in known_names:
            if name in text:
                mentions.append(
                    EntityMention(
                        name=name,
                        type="item",
                        context=f"使用物品：{name}",
                    )
                )

        return mentions

    def _extract_techniques_used(self, text: str, character_name: str) -> list[str]:
        """提取角色使用的功法。"""
        techniques = []

        # 查找角色附近的功法使用描述
        for match in re.finditer(character_name, text):
            context_start = max(0, match.start() - 20)
            context_end = min(len(text), match.end() + 100)
            context = text[context_start:context_end]

            for tech_match in self.technique_regex.finditer(context):
                technique = tech_match.group(1)
                if technique and len(technique) >= 2:
                    techniques.append(technique)

        return list(set(techniques))


class HardValidator:
    """
    硬校验规则引擎 - 基于数据库的确定性冲突检测。

    检测规则：
    - CR-001: 角色境界不能倒退（除非有明确突破事件）
    - CR-002: 已死亡角色不能无故出现
    - CR-003: 同章内角色位移应合理
    - CR-004: 角色使用的功法必须在已学列表内
    - CR-005: 时间线不能倒退
    - CR-006: 已消耗的物品不能再次使用
    """

    def __init__(
        self,
        db_session: AsyncSession | None = None,
        entity_extractor: EntityExtractor | None = None,
    ) -> None:
        """
        初始化硬校验引擎。

        Args:
            db_session: 数据库会话
            entity_extractor: 实体提取器
        """
        self.db = db_session
        self.extractor = entity_extractor or EntityExtractor()

    async def validate_chapter(
        self,
        chapter_text: str,
        chapter_number: int,
        project_id: str,
        known_characters: list[str] | None = None,
        known_items: list[str] | None = None,
    ) -> list[Conflict]:
        """
        执行全部硬校验规则，返回冲突列表。

        Args:
            chapter_text: 章节文本
            chapter_number: 章节号
            project_id: 项目ID
            known_characters: 已知角色名列表
            known_items: 已知物品名列表

        Returns:
            list[Conflict]: 冲突列表
        """
        conflicts = []

        # 创建数据库会话
        async with SessionLocal() as session:
            # 1. 从正文中提取实体提及
            entities = await self.extractor.extract(
                chapter_text, known_characters, known_items
            )

            # 2. 并行执行各项校验
            check_tasks = [
                self._check_realm_consistency(
                    entities, chapter_number, project_id, chapter_text, session
                ),
                self._check_dead_characters(
                    entities, chapter_number, project_id, session
                ),
                self._check_technique_ownership(
                    entities, chapter_number, project_id, session
                ),
                self._check_item_consumption(
                    entities, chapter_number, project_id, session
                ),
                self._check_location_plausibility(
                    entities, chapter_number, project_id, session
                ),
                self._check_timeline_consistency(
                    chapter_text, chapter_number, project_id, session
                ),
            ]

            results = await asyncio.gather(*check_tasks)
            for result in results:
                conflicts.extend(result)

        return conflicts

    async def _check_realm_consistency(
        self,
        entities: ExtractedEntities,
        chapter_number: int,
        project_id: str,
        chapter_text: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-001: 角色境界不能倒退（除非有明确突破事件）。

        检测逻辑：
        1. 从文本中提取角色和境界提及
        2. 批量查询数据库中所有提及角色的当前境界
        3. 如果文本中的境界低于数据库中的境界，检查是否有突破描述
        4. 如果没有突破描述，则报告冲突
        """
        conflicts = []

        # 过滤出有境界提及的角色
        characters_with_realm = [char for char in entities.characters if char.realm_mentioned]
        if not characters_with_realm:
            return conflicts

        # 批量查询：一次性获取所有角色的境界状态
        character_names = [char.name for char in characters_with_realm]
        query = text("""
            SELECT name, realm, sub_realm
            FROM character_state
            WHERE project_id = :project_id AND name = ANY(:names)
        """)

        result = await session.execute(
            query,
            {"project_id": project_id, "names": character_names},
        )
        db_states = await result.fetchall()

        # 构建角色名到境界的映射
        realm_map = {row[0]: row[1] for row in db_states}

        # 检查每个角色
        for char in characters_with_realm:
            db_realm = realm_map.get(char.name)
            if db_realm and db_realm != char.realm_mentioned:
                # 检查是否本章有突破描写
                has_breakthrough = self._check_breakthrough_context(
                    chapter_text, char.name
                )

                if not has_breakthrough:
                    conflicts.append(
                        Conflict(
                            rule="CR-001",
                            type=ConflictType.REALM_REGRESSION,
                            severity=ConflictSeverity.CRITICAL,
                            description=(
                                f"{char.name} 境界应为「{db_realm}」，"
                                f"正文写了「{char.realm_mentioned}」"
                            ),
                            entity_name=char.name,
                            suggested_fix=f"修正为「{db_realm}」或添加突破剧情",
                            chapter_number=chapter_number,
                        )
                    )

        return conflicts

    def _check_breakthrough_context(
        self, chapter_text: str, character_name: str
    ) -> bool:
        """检查上下文中是否有突破描述。"""
        for keyword in EntityExtractor.BREAKTHROUGH_KEYWORDS:
            if keyword in chapter_text and character_name in chapter_text:
                # 检查关键词和角色名是否在相近位置
                kw_index = chapter_text.index(keyword)
                char_index = chapter_text.index(character_name)
                if abs(kw_index - char_index) < 200:
                    return True
        return False

    async def _check_dead_characters(
        self,
        entities: ExtractedEntities,
        chapter_number: int,
        project_id: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-002: 已死亡角色不能无故出现。

        检测逻辑：
        1. 批量查询所有提及角色的健康状态
        2. 如果状态为 dead，批量检查是否有复活设定
        3. 如果没有复活设定，报告冲突
        """
        conflicts = []

        if not entities.characters:
            return conflicts

        # 批量查询：一次性获取所有角色的健康状态
        character_names = [char.name for char in entities.characters]
        query = text("""
            SELECT name, health_status, last_appeared_chapter
            FROM character_state
            WHERE project_id = :project_id AND name = ANY(:names)
        """)

        result = await session.execute(
            query,
            {"project_id": project_id, "names": character_names},
        )
        db_states = await result.fetchall()

        # 过滤出死亡角色
        dead_characters = [(row[0], row[2]) for row in db_states if row[1] == "dead"]
        if not dead_characters:
            return conflicts

        # 批量查询：一次性检查所有死亡角色是否有复活设定
        dead_names = [name for name, _ in dead_characters]
        revival_query = text("""
            SELECT DISTINCT array_to_string(entities, ',') as entity_name
            FROM fact_store
            WHERE project_id = :project_id
              AND fact_type = 'event'
              AND content LIKE '%复活%'
              AND is_active = TRUE
              AND EXISTS (
                  SELECT 1 FROM unnest(entities) e WHERE e = ANY(:names)
              )
        """)

        revival_result = await session.execute(
            revival_query,
            {"project_id": project_id, "names": dead_names},
        )
        revival_rows = await revival_result.fetchall()

        # 构建有复活设定的角色集合
        revived_names = set()
        for row in revival_rows:
            # entity_name 可能是逗号分隔的多个角色
            for name in row[0].split(','):
                revived_names.add(name.strip())

        # 检查每个死亡角色
        for char_name, last_chapter in dead_characters:
            if char_name not in revived_names:
                conflicts.append(
                    Conflict(
                        rule="CR-002",
                        type=ConflictType.DEAD_CHARACTER,
                        severity=ConflictSeverity.CRITICAL,
                        description=(
                            f"{char_name} 已在第{last_chapter}章死亡，本章不应出现"
                        ),
                        entity_name=char_name,
                        suggested_fix="删除该角色出场，或添加复活/回忆剧情说明",
                        chapter_number=chapter_number,
                    )
                )

        return conflicts

    async def _check_technique_ownership(
        self,
        entities: ExtractedEntities,
        chapter_number: int,
        project_id: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-004: 角色使用的功法必须在已学列表内。

        检测逻辑：
        1. 提取角色使用的功法
        2. 批量查询所有使用功法的角色的已学功法列表
        3. 检查使用的功法是否在已学列表内
        """
        conflicts = []

        # 过滤出有使用功法的角色
        characters_with_techniques = [char for char in entities.characters if char.techniques_used]
        if not characters_with_techniques:
            return conflicts

        # 批量查询：一次性获取所有角色的功法
        character_names = [char.name for char in characters_with_techniques]
        query = text("""
            SELECT name, techniques
            FROM character_state
            WHERE project_id = :project_id AND name = ANY(:names)
        """)

        result = await session.execute(
            query,
            {"project_id": project_id, "names": character_names},
        )
        db_states = await result.fetchall()

        # 构建角色名到功法列表的映射
        techniques_map = {}
        for row in db_states:
            name = row[0]
            techniques = row[1]
            if techniques:
                techniques_map[name] = set(techniques if isinstance(techniques, list) else [])

        # 检查每个角色
        for char in characters_with_techniques:
            known = techniques_map.get(char.name, set())
            for tech in char.techniques_used:
                if tech not in known:
                    conflicts.append(
                        Conflict(
                            rule="CR-004",
                            type=ConflictType.TECHNIQUE_OWNERSHIP,
                            severity=ConflictSeverity.MAJOR,
                            description=(
                                f"{char.name} 使用了未习得的功法「{tech}」"
                                f"，已知功法：{sorted(known)}"
                            ),
                            entity_name=char.name,
                            suggested_fix=f"替换为已学功法，或添加习得「{tech}」的剧情",
                            chapter_number=chapter_number,
                            metadata={"technique": tech, "known_techniques": list(known)},
                        )
                    )

        return conflicts

    async def _check_item_consumption(
        self,
        entities: ExtractedEntities,
        chapter_number: int,
        project_id: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-006: 已消耗的物品不能再次使用。

        检测逻辑：
        1. 查询物品的消耗记录
        2. 如果物品已在之前章节中消耗/损毁，报告冲突
        """
        conflicts = []

        for item in entities.items:
            query = text("""
                SELECT chapter, content
                FROM fact_store
                WHERE project_id = :project_id
                  AND :item = ANY(entities)
                  AND fact_type = 'event'
                  AND (content LIKE '%消耗%' OR content LIKE '%用完%' OR content LIKE '%碎裂%')
                  AND is_active = TRUE
                ORDER BY chapter DESC
                LIMIT 1
            """)

            result = await session.execute(
                query,
                {"project_id": project_id, "item": item.name},
            )
            consumed = await result.fetchone()

            if consumed and consumed[0] < chapter_number:
                conflicts.append(
                    Conflict(
                        rule="CR-006",
                        type=ConflictType.ITEM_CONSUMPTION,
                        severity=ConflictSeverity.MINOR,
                        description=(
                            f"「{item.name}」已在第{consumed[0]}章消耗/损毁，不应再出现"
                        ),
                        entity_name=item.name,
                        suggested_fix="删除该物品使用，或说明已重新获取",
                        chapter_number=chapter_number,
                    )
                )

        return conflicts

    async def _check_location_plausibility(
        self,
        entities: ExtractedEntities,
        chapter_number: int,
        project_id: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-003: 同章内角色位移应合理。

        检测逻辑：
        1. 提取角色在章节中出现的地点
        2. 检查地点间距离是否合理（基于 M03 世界规则中的地理信息）
        3. 如果距离过远且没有时间跳跃说明，报告冲突
        """
        conflicts = []

        # 获取项目的地理信息（从 M03 世界规则中）
        geography_data = await self._get_geography_data(project_id, session)
        if not geography_data or not geography_data.get("locations"):
            # 如果没有地理信息，无法进行距离检查
            return conflicts

        # 构建地点距离矩阵
        distance_matrix = self._build_distance_matrix(geography_data["locations"])

        # 提取角色位置出现顺序
        character_locations = self._extract_character_locations(entities)

        # 检查每个角色的位置变化
        for character, locations in character_locations.items():
            if len(locations) < 2:
                continue

            for i in range(len(locations) - 1):
                loc1 = locations[i]
                loc2 = locations[i + 1]

                # 检查是否有明确的时间跳跃标记
                has_time_skip = self._has_time_skip_between(entities, loc1, loc2)

                if not has_time_skip:
                    # 计算距离
                    distance = self._get_distance(distance_matrix, loc1["name"], loc2["name"])

                    # 如果距离过大且没有时间说明，报告冲突
                    if distance and distance > self.MAX_REASONABLE_DISTANCE:
                        conflicts.append(
                            Conflict(
                                rule="CR-003",
                                type=ConflictType.LOCATION_PLAUSIBILITY,
                                severity=ConflictSeverity.MAJOR,
                                description=(
                                    f"角色 {character} 在同章内从 {loc1['name']} 移动到 {loc2['name']}，"
                                    f"距离约 {distance} 公里，但缺乏时间跳跃说明"
                                ),
                                entity_name=character,
                                suggested_fix="添加时间跳跃说明（如「御剑飞行三日后」）",
                                chapter_number=chapter_number,
                                metadata={
                                    "from_location": loc1["name"],
                                    "to_location": loc2["name"],
                                    "estimated_distance_km": distance,
                                },
                            )
                        )

        return conflicts

    async def _get_geography_data(
        self, project_id: str, session: AsyncSession
    ) -> dict[str, Any] | None:
        """
        从项目设定中获取地理信息。

        Returns:
            地理数据字典，包含地点和距离信息
        """
        from src.models.project_setting import ProjectSetting

        result = await session.execute(
            select(ProjectSetting).where(
                ProjectSetting.project_id == project_id,
                ProjectSetting.setting_type == "world",
            )
        )
        scalars_result = await result.scalars()

        world_settings = await scalars_result.all()

        for setting in world_settings:
            content = setting.content
            if isinstance(content, dict) and "geography" in content:
                return content["geography"]

        return None

    def _build_distance_matrix(
        self, locations: list[dict[str, Any]]
    ) -> dict[str, dict[str, float]]:
        """
        构建地点距离矩阵。

        Args:
            locations: 地点列表，每个地点包含 name, coordinates, neighbors 等

        Returns:
            距离矩阵 {loc1: {loc2: distance_km}}
        """
        distance_matrix = {}

        # 初始化矩阵
        for loc in locations:
            distance_matrix[loc["name"]] = {}

        # 填充已知距离（从设定中）
        for loc in locations:
            loc_name = loc["name"]
            neighbors = loc.get("neighbors", [])
            for neighbor in neighbors:
                neighbor_name = neighbor["name"]
                distance = neighbor.get("distance_km", 0)

                if loc_name in distance_matrix and neighbor_name in distance_matrix:
                    distance_matrix[loc_name][neighbor_name] = distance
                    if neighbor_name not in distance_matrix:
                        distance_matrix[neighbor_name] = {}
                    distance_matrix[neighbor_name][loc_name] = distance

        # 计算缺失的距离（基于坐标）
        for i, loc1 in enumerate(locations):
            for j, loc2 in enumerate(locations):
                if i >= j:
                    continue

                loc1_name = loc1["name"]
                loc2_name = loc2["name"]

                # 如果距离未定义且有坐标信息，计算欧几里得距离
                if (
                    loc2_name not in distance_matrix.get(loc1_name, {})
                    and "coordinates" in loc1
                    and "coordinates" in loc2
                ):
                    coord1 = loc1["coordinates"]
                    coord2 = loc2["coordinates"]
                    distance = self._calculate_distance_from_coordinates(coord1, coord2)

                    distance_matrix[loc1_name][loc2_name] = distance
                    distance_matrix[loc2_name][loc1_name] = distance

        return distance_matrix

    def _calculate_distance_from_coordinates(
        self, coord1: dict[str, float], coord2: dict[str, float]
    ) -> float:
        """
        根据坐标计算距离（简化版）。

        使用简化的平面距离公式，实际应用中可考虑使用 Haversine 公式计算球面距离。
        """
        dx = coord2.get("x", 0) - coord1.get("x", 0)
        dy = coord2.get("y", 0) - coord1.get("y", 0)
        return (dx**2 + dy**2) ** 0.5

    def _get_distance(
        self, distance_matrix: dict[str, dict[str, float]], loc1: str, loc2: str
    ) -> float | None:
        """获取两个地点之间的距离。"""
        return distance_matrix.get(loc1, {}).get(loc2)

    def _extract_character_locations(
        self, entities: ExtractedEntities
    ) -> dict[str, list[dict[str, Any]]]:
        """
        从实体中提取角色的位置出现顺序。

        Returns:
            {character_name: [{name, position, context}, ...]}
        """
        character_locations = {}

        for entity in entities.characters:
            char_name = entity["name"]
            if char_name not in character_locations:
                character_locations[char_name] = []

            # 提取该角色在文本中出现的位置
            for location in entity.get("locations", []):
                character_locations[char_name].append(location)

        return character_locations

    def _has_time_skip_between(
        self, entities: ExtractedEntities, loc1: dict, loc2: dict
    ) -> bool:
        """
        检查两个位置之间是否有明确的时间跳跃标记。

        检测关键词如：三天后、次日、数日后、瞬移等。
        """
        import re

        time_skip_patterns = [
            r"三[天时]后",
            r"数[天时]后",
            r"次日",
            r"第二天",
            r"过了一[夜天]",
            r"瞬移",
            r"传送",
            r"御剑飞行.*[一二三四五六七八九十][天时]",
        ]

        context = loc2.get("context", "")
        for pattern in time_skip_patterns:
            if re.search(pattern, context):
                return True

        return False

    # 最大合理移动距离（公里），超过此距离需要时间说明
    MAX_REASONABLE_DISTANCE = 500

    async def _check_timeline_consistency(
        self,
        chapter_text: str,
        chapter_number: int,
        project_id: str,
        session: AsyncSession,
    ) -> list[Conflict]:
        """
        CR-005: 时间线不能倒退。

        检测逻辑：
        1. 提取章节中的时间标记（如"三日后"、"次日"等）
        2. 查询数据库中最新的时间线状态
        3. 检查是否有时间倒退的冲突
        """
        conflicts = []

        # 提取章节中的时间标记
        time_markers = self._extract_time_markers(chapter_text)

        if not time_markers:
            # 如果没有明确的时间标记，假设是紧接上一章
            return conflicts

        # 查询最新时间线状态
        query = text("""
            SELECT chapter, timeline_position, current_time
            FROM timeline_event
            WHERE project_id = :project_id
            ORDER BY chapter DESC
            LIMIT 1
        """)

        result = await session.execute(
            query,
            {"project_id": project_id},
        )
        latest_timeline = await result.fetchone()

        if not latest_timeline:
            # 如果没有时间线记录，无法检查
            return conflicts

        latest_chapter, latest_position, latest_time = latest_timeline

        # 检查时间倒退
        for marker in time_markers:
            marker_value = self._parse_time_marker(marker)
            if marker_value is None:
                continue

            latest_value = self._parse_time_marker(latest_time) if latest_time else None

            if latest_value is not None and marker_value < latest_value:
                # 检查是否有闪回/回忆标记
                has_flashback = self._has_flashback_marker(chapter_text, marker)

                if not has_flashback:
                    conflicts.append(
                        Conflict(
                            rule="CR-005",
                            type=ConflictType.TIMELINE_REGRESSION,
                            severity=ConflictSeverity.MAJOR,
                            description=(
                                f"时间线可能倒退：本章提到「{marker}」，"
                                f"但第{latest_chapter}章已到「{latest_time}」"
                            ),
                            entity_name=None,
                            suggested_fix="修正时间描述，或添加闪回/回忆标记",
                            chapter_number=chapter_number,
                            metadata={
                                "current_marker": marker,
                                "latest_marker": latest_time,
                                "latest_chapter": latest_chapter,
                            },
                        )
                    )

        return conflicts

    def _extract_time_markers(self, text: str) -> list[str]:
        """提取文本中的时间标记。"""
        import re

        time_patterns = [
            r'第[一二三四五六七八九十\d]+章',
            r'[一二三四五六七八九十\d]+[天日月年]后',
            r'次日',
            r'次日',
            r'次日',
            r'\d{4}年\d{1,2}月',
            r'春[夏秋冬]',
        ]

        markers = []
        for pattern in time_patterns:
            matches = re.findall(pattern, text)
            markers.extend(matches)

        return list(set(markers))

    def _parse_time_marker(self, marker: str) -> int | None:
        """解析时间标记为可比较的数值。"""
        import re
        import logging

        logger = logging.getLogger(__name__)

        # 章节号
        chapter_match = re.search(r'第([一二三四五六七八九十\d]+)章', marker)
        if chapter_match:
            num_str = chapter_match.group(1)
            try:
                # 尝试转换数字
                if num_str.isdigit():
                    return int(num_str)
                # 转换中文数字
                cn_nums = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
                           '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
                return cn_nums.get(num_str, 0)
            except (ValueError, KeyError) as e:
                logger.debug(f"章节号解析失败: marker={marker}, num_str={num_str}, error={e}")

        # 天数
        day_match = re.search(r'(\d+)[天日后]', marker)
        if day_match:
            try:
                return int(day_match.group(1))
            except ValueError as e:
                logger.debug(f"天数解析失败: marker={marker}, error={e}")

        # 次日/第二天 = 1
        if '次日' in marker or '第二天' in marker:
            return 1

        logger.debug(f"无法解析时间标记: marker={marker}")
        return None

    def _has_flashback_marker(self, text: str, time_marker: str) -> bool:
        """检查时间标记附近是否有闪回/回忆标记。"""
        # 查找时间标记在文本中的位置
        marker_index = text.find(time_marker)
        if marker_index == -1:
            return False

        # 检查前后50个字符内是否有闪回标记
        context_start = max(0, marker_index - 50)
        context_end = min(len(text), marker_index + len(time_marker) + 50)
        context = text[context_start:context_end]

        flashback_keywords = ['回忆', '想起', '梦到', '往事', '曾经', '当年', '那时']
        return any(keyword in context for keyword in flashback_keywords)


class DualTrackValidator:
    """
    双轨校验调度器 - 规则引擎 + LLM 并行执行。

    设计理念：
    - HardValidator 和 ConsistencyChecker 并行执行，不增加总耗时
    - 硬校验的 critical 冲突直接覆盖 LLM 判断
    - 结果去重合并后提供完整报告
    """

    def __init__(
        self,
        hard_validator: HardValidator,
        soft_checker: "ConsistencyChecker",  # type: ignore
    ) -> None:
        """
        初始化双轨校验器。

        Args:
            hard_validator: 硬校验引擎
            soft_checker: 软校验引擎
        """
        self.hard = hard_validator
        self.soft = soft_checker

    async def validate(
        self,
        chapter_content: Any,
        fact_store: Any,
        chapter_number: int,
        project_id: str,
        known_characters: list[str] | None = None,
        known_items: list[str] | None = None,
    ) -> "ConsistencyCheckResult":  # type: ignore
        """
        并行执行硬校验 + 软校验，合并结果。

        Args:
            chapter_content: 章节内容
            fact_store: 事实库
            chapter_number: 章节号
            project_id: 项目ID
            known_characters: 已知角色名列表
            known_items: 已知物品名列表

        Returns:
            ConsistencyCheckResult: 合并后的校验结果
        """
        # 并行执行
        hard_task = asyncio.create_task(
            self.hard.validate_chapter(
                chapter_content.content if hasattr(chapter_content, "content") else chapter_content,
                chapter_number,
                project_id,
                known_characters,
                known_items,
            )
        )
        soft_task = asyncio.create_task(
            self.soft.check(chapter_content, fact_store)
        )

        hard_conflicts, soft_result = await asyncio.gather(hard_task, soft_task)

        # 合并结果
        merged_conflicts = self._merge_conflicts(hard_conflicts, soft_result.conflicts)

        has_critical = any(
            c.severity == ConflictSeverity.CRITICAL
            for c in merged_conflicts
        )

        from src.validators.consistency_checker import ConsistencyCheckResult

        return ConsistencyCheckResult(
            total_facts=soft_result.total_facts,
            conflicts=merged_conflicts,
            conflict_rate=len(merged_conflicts) / max(soft_result.total_facts, 1),
            has_critical_conflict=has_critical,
        )

    def _merge_conflicts(
        self,
        hard_conflicts: list[Conflict],
        soft_conflicts: list[Any],
    ) -> list[Conflict]:
        """
        合并硬校验和软校验的冲突，去重并排序。

        优先级：硬校验 > 软校验
        """
        # 转换软校验冲突为 Conflict 对象
        normalized_soft = []
        for sc in soft_conflicts:
            if isinstance(sc, Conflict):
                normalized_soft.append(sc)
            elif hasattr(sc, "to_dict"):
                normalized_soft.append(Conflict(**sc.to_dict()))
            elif isinstance(sc, dict):
                normalized_soft.append(
                    Conflict(
                        rule=sc.get("rule", ""),
                        type=ConflictType(sc.get("type", "unknown")),
                        severity=ConflictSeverity(sc.get("severity", "minor")),
                        description=sc.get("description", ""),
                        entity_name=sc.get("entity_name"),
                        suggested_fix=sc.get("suggested_fix"),
                        chapter_number=sc.get("chapter_number"),
                    )
                )

        # 去重：如果硬校验已发现同一实体的同类冲突，去除软校验的重复项
        seen = set()
        merged = []

        # 先添加硬校验冲突
        for hc in hard_conflicts:
            key = (hc.type.value, hc.entity_name)
            seen.add(key)
            merged.append(hc)

        # 添加软校验冲突（去重）
        for sc in normalized_soft:
            key = (sc.type.value, sc.entity_name)
            if key not in seen:
                merged.append(sc)

        # 按严重程度排序
        severity_order = {
            ConflictSeverity.CRITICAL: 0,
            ConflictSeverity.MAJOR: 1,
            ConflictSeverity.MINOR: 2,
        }

        return sorted(merged, key=lambda c: (severity_order[c.severity], c.rule))
