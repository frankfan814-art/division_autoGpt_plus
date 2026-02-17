"""M01-M07 验证服务 - FoundationValidatorService。

提供基础设定引擎的验证逻辑，确保输入数据的完整性和一致性。
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.project import Project
from src.core.exceptions import AppException, ErrorCode

logger = logging.getLogger(__name__)


class ValidationSeverity(str, Enum):
    """验证严重级别。"""

    INFO = "info"  # 信息提示
    WARNING = "warning"  # 警告
    ERROR = "error"  # 错误（阻止执行）


@dataclass
class ValidationResult:
    """验证结果。"""

    is_valid: bool
    severity: ValidationSeverity
    field: str
    message: str
    suggestion: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "is_valid": self.is_valid,
            "severity": self.severity.value,
            "field": self.field,
            "message": self.message,
            "suggestion": self.suggestion,
        }


class FoundationValidatorService:
    """
    基础设定验证服务。

    功能：
    - M01 项目定位验证
    - M02 故事母题验证
    - M03 世界规则验证
    - M04-M07 体系设定验证
    - 跨引擎一致性检查
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化验证服务。

        Args:
            db: 数据库会话
        """
        self.db = db

    async def validate_m01_project_positioning(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M01 项目定位输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选，用于更新场景）

        Returns:
            验证结果列表
        """
        results = []

        # 必填字段检查
        required_fields = {
            "project_name": "项目名称",
            "genre": "题材类型",
            "target_chapters": "目标章节数",
            "target_words_per_chapter": "每章目标字数",
        }

        for field, display_name in required_fields.items():
            if field not in input_data or not input_data[field]:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    field=field,
                    message=f"缺少必填字段: {display_name}",
                    suggestion=f"请提供 {display_name}",
                ))

        # 题材类型验证
        if "genre" in input_data:
            valid_genres = [
                "玄幻", "仙侠", "武侠", "奇幻", "都市",
                "历史", "军事", "科幻", "游戏", "同人"
            ]
            if input_data["genre"] not in valid_genres:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    field="genre",
                    message=f"无效的题材类型: {input_data['genre']}",
                    suggestion=f"支持的题材: {', '.join(valid_genres)}",
                ))

        # 目标章节范围验证
        if "target_chapters" in input_data:
            try:
                target_chapters = int(input_data["target_chapters"])
                if target_chapters < 100:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.WARNING,
                        field="target_chapters",
                        message=f"目标章节数过少: {target_chapters}",
                        suggestion="建议目标章节至少 100 章",
                    ))
                elif target_chapters > 10000:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.WARNING,
                        field="target_chapters",
                        message=f"目标章节数过多: {target_chapters}",
                        suggestion="建议目标章节不超过 10000 章",
                    ))
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    field="target_chapters",
                    message="目标章节数必须是数字",
                    suggestion="请提供有效的章节数",
                ))

        # 禁区清单检查
        if "restricted_zones" in input_data:
            restricted = input_data["restricted_zones"]
            if isinstance(restricted, list) and len(restricted) > 20:
                results.append(ValidationResult(
                    is_valid=True,
                    severity=ValidationSeverity.INFO,
                    field="restricted_zones",
                    message=f"禁区清单项数较多: {len(restricted)}",
                    suggestion="过多的禁区可能限制创作空间",
                ))

        return results

    async def validate_m02_story_theme(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M02 故事母题输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 必填字段检查
        if "protagonist_arc" not in input_data:
            results.append(ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.WARNING,
                field="protagonist_arc",
                message="缺少主角弧光设定",
                suggestion="建议定义主角的成长弧线",
            ))

        if "final_boss" not in input_data:
            results.append(ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.WARNING,
                field="final_boss",
                message="缺少最终 Boss 设定",
                suggestion="建议定义故事的最终冲突对象",
            ))

        # 核心冲突验证
        if "core_conflict" in input_data:
            conflict = input_data["core_conflict"]
            if len(conflict) < 10:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="core_conflict",
                    message="核心冲突描述过短",
                    suggestion="建议至少提供 10 字的冲突描述",
                ))

        # 主题深度验证
        if "theme_depth" in input_data:
            valid_depths = ["浅层", "中层", "深层", "哲思"]
            if input_data["theme_depth"] not in valid_depths:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="theme_depth",
                    message=f"无效的主题深度: {input_data['theme_depth']}",
                    suggestion=f"支持的深度: {', '.join(valid_depths)}",
                ))

        return results

    async def validate_m03_world_rules(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M03 世界规则输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 禁忌规则验证
        if "taboos" in input_data:
            taboos = input_data["taboos"]
            if isinstance(taboos, list):
                if len(taboos) == 0:
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.INFO,
                        field="taboos",
                        message="未定义禁忌规则",
                        suggestion="禁忌规则可以增加世界观的深度",
                    ))
                elif len(taboos) > 50:
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.WARNING,
                        field="taboos",
                        message=f"禁忌规则过多: {len(taboos)}",
                        suggestion="过多的禁忌可能影响故事流畅度",
                    ))

        # 例外规则验证
        if "exceptions" in input_data:
            exceptions = input_data["exceptions"]
            if isinstance(exceptions, list):
                taboos = input_data.get("taboos", [])
                if len(exceptions) > len(taboos):
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.WARNING,
                        field="exceptions",
                        message="例外规则数量超过禁忌规则",
                        suggestion="例外规则应该少于禁忌规则",
                    ))

        # 力量体系类型验证
        if "power_system_type" in input_data:
            valid_types = [
                "修仙", "魔法", "科技", "武道", "异能",
                "混合", "其他"
            ]
            if input_data["power_system_type"] not in valid_types:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="power_system_type",
                    message=f"未知的力量体系类型: {input_data['power_system_type']}",
                    suggestion=f"支持的类型: {', '.join(valid_types)}",
                ))

        return results

    async def validate_m04_cultivation_system(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M04 修炼体系输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 境界等级验证
        if "realms" in input_data:
            realms = input_data["realms"]
            if isinstance(realms, list):
                if len(realms) < 3:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.WARNING,
                        field="realms",
                        message=f"境界等级过少: {len(realms)}",
                        suggestion="建议至少定义 3 个境界等级",
                    ))

                # 检查境界名称一致性
                realm_names = [r.get("name", "") for r in realms if isinstance(r, dict)]
                if len(realm_names) != len(set(realm_names)):
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.ERROR,
                        field="realms",
                        message="存在重复的境界名称",
                        suggestion="请确保每个境界的名称唯一",
                    ))

        # 突破条件验证
        if "breakthrough_conditions" in input_data:
            conditions = input_data["breakthrough_conditions"]
            if isinstance(conditions, dict):
                realms = input_data.get("realms", [])
                if len(conditions) != len(realms) - 1:
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.INFO,
                        field="breakthrough_conditions",
                        message="突破条件数量与境界数量不匹配",
                        suggestion="通常需要为每个境界晋升定义突破条件",
                    ))

        return results

    async def validate_m05_golden_finger(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M05 金手指输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 金手指类型验证
        if "type" in input_data:
            valid_types = [
                "系统", "空间", "重生", "穿越",
                "血脉", "神器", "秘法", "其他"
            ]
            if input_data["type"] not in valid_types:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="type",
                    message=f"未知的金手指类型: {input_data['type']}",
                    suggestion=f"支持的类型: {', '.join(valid_types)}",
                ))

        # 成长机制验证
        if "growth_mechanism" in input_data:
            mechanism = input_data["growth_mechanism"]
            if mechanism not in ["线性", "阶梯", "爆发", "自定义"]:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="growth_mechanism",
                    message=f"未知的成长机制: {mechanism}",
                    suggestion="支持的机制: 线性, 阶梯, 爆发, 自定义",
                ))

        # 觉醒条件验证
        if "awakening_condition" in input_data:
            condition = input_data["awakening_condition"]
            if len(condition) < 5:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.WARNING,
                    field="awakening_condition",
                    message="觉醒条件描述过短",
                    suggestion="建议提供更详细的觉醒条件",
                ))

        return results

    async def validate_m06_artifacts(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M06 功法法宝输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 功法验证
        if "techniques" in input_data:
            techniques = input_data["techniques"]
            if isinstance(techniques, list):
                for i, technique in enumerate(techniques):
                    if isinstance(technique, dict):
                        if "name" not in technique:
                            results.append(ValidationResult(
                                is_valid=False,
                                severity=ValidationSeverity.ERROR,
                                field=f"techniques[{i}]",
                                message=f"第 {i+1} 个功法缺少名称",
                                suggestion="请为每个功法定义名称",
                            ))

                        if "rank" in technique:
                            valid_ranks = ["凡级", "灵级", "玄级", "地级", "天级", "仙级", "神级"]
                            if technique["rank"] not in valid_ranks:
                                results.append(ValidationResult(
                                    is_valid=False,
                                    severity=ValidationSeverity.WARNING,
                                    field=f"techniques[{i}].rank",
                                    message=f"第 {i+1} 个功法的等级无效",
                                    suggestion=f"支持的等级: {', '.join(valid_ranks)}",
                                ))

        # 法宝验证
        if "artifacts" in input_data:
            artifacts = input_data["artifacts"]
            if isinstance(artifacts, list):
                for i, artifact in enumerate(artifacts):
                    if isinstance(artifact, dict):
                        if "name" not in artifact:
                            results.append(ValidationResult(
                                is_valid=False,
                                severity=ValidationSeverity.ERROR,
                                field=f"artifacts[{i}]",
                                message=f"第 {i+1} 个法宝缺少名称",
                                suggestion="请为每个法宝定义名称",
                            ))

                        if "type" in artifact:
                            valid_types = ["剑", "刀", "枪", "鼎", "珠", "镜", "塔", "印", "其他"]
                            if artifact["type"] not in valid_types:
                                results.append(ValidationResult(
                                    is_valid=False,
                                    severity=ValidationSeverity.WARNING,
                                    field=f"artifacts[{i}].type",
                                    message=f"第 {i+1} 个法宝的类型无效",
                                    suggestion=f"支持的类型: {', '.join(valid_types)}",
                                ))

        # 炼制规则验证
        if "refining_rules" in input_data:
            rules = input_data["refining_rules"]
            if isinstance(rules, list) and len(rules) == 0:
                results.append(ValidationResult(
                    is_valid=True,
                    severity=ValidationSeverity.INFO,
                    field="refining_rules",
                    message="未定义炼制规则",
                    suggestion="炼制规则可以增加法宝体系的深度",
                ))

        return results

    async def validate_m07_faction(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M07 势力结构输入。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        # 势力列表验证
        if "factions" in input_data:
            factions = input_data["factions"]
            if isinstance(factions, list):
                if len(factions) < 2:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.WARNING,
                        field="factions",
                        message=f"势力数量过少: {len(factions)}",
                        suggestion="建议至少定义 2 个势力以形成冲突",
                    ))

                # 检查势力名称唯一性
                faction_names = [f.get("name", "") for f in factions if isinstance(f, dict)]
                if len(faction_names) != len(set(faction_names)):
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.ERROR,
                        field="factions",
                        message="存在重复的势力名称",
                        suggestion="请确保每个势力的名称唯一",
                    ))

        # 关系矩阵验证
        if "relationship_matrix" in input_data:
            matrix = input_data["relationship_matrix"]
            if isinstance(matrix, dict):
                factions = input_data.get("factions", [])
                faction_names = [f.get("name", "") for f in factions if isinstance(f, dict)]

                for faction_a, relations in matrix.items():
                    if faction_a not in faction_names:
                        results.append(ValidationResult(
                            is_valid=False,
                            severity=ValidationSeverity.WARNING,
                            field="relationship_matrix",
                            message=f"关系矩阵包含未定义的势力: {faction_a}",
                            suggestion="请确保关系矩阵中的所有势力都已定义",
                        ))

                    if isinstance(relations, dict):
                        for faction_b, relation in relations.items():
                            valid_relations = ["盟友", "中立", "敌对", "从属", "竞争"]
                            if relation not in valid_relations:
                                results.append(ValidationResult(
                                    is_valid=False,
                                    severity=ValidationSeverity.WARNING,
                                    field="relationship_matrix",
                                    message=f"无效的关系类型: {relation}",
                                    suggestion=f"支持的关系: {', '.join(valid_relations)}",
                                ))

        # 冲突系统验证
        if "conflict_system" in input_data:
            conflict = input_data["conflict_system"]
            if isinstance(conflict, dict):
                if "enabled" in conflict and conflict["enabled"]:
                    if "triggers" not in conflict:
                        results.append(ValidationResult(
                            is_valid=True,
                            severity=ValidationSeverity.INFO,
                            field="conflict_system",
                            message="冲突系统已启用但未定义触发条件",
                            suggestion="建议定义冲突触发条件",
                        ))

        return results

    async def validate_cross_engine_consistency(
        self,
        project_id: str,
    ) -> list[ValidationResult]:
        """
        验证跨引擎一致性。

        Args:
            project_id: 项目 ID

        Returns:
            验证结果列表
        """
        results = []

        # 获取项目数据
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            results.append(ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                field="project",
                message="项目不存在",
                suggestion="请先创建项目",
            ))
            return results

        # 深度一致性检查：M04 修炼体系 vs M03 世界规则
        # 检查修炼体系是否与世界观底力一致
        try:
            from src.models.foundation import CultivationSystem, WorldRules

            # 获取 M04 修炼体系数据
            m04_result = await self.db.execute(
                select(CultivationSystem).where(
                    CultivationSystem.project_id == project_id
                )
            )
            cultivation = await m04_result.scalar_one_or_none()

            # 获取 M03 世界规则数据
            m03_result = await self.db.execute(
                select(WorldRules).where(
                    WorldRules.project_id == project_id
                )
            )
            world_rules = await m03_result.scalar_one_or_none()

            if cultivation and world_rules:
                # 检查力量体系类型一致性
                if cultivation.power_system_type:
                    expected_power_type = world_rules.power_system_type
                    if cultivation.power_system_type != expected_power_type:
                        results.append(ValidationResult(
                            is_valid=False,
                            severity=ValidationSeverity.WARNING,
                            field="cultivation_system.power_system_type",
                            message=f"修炼体系的力量类型 ({cultivation.power_system_type}) 与世界规则定义 ({expected_power_type}) 不一致",
                            suggestion=f"建议将修炼体系的力量类型改为 {expected_power_type}",
                        ))

                # 检查禁忌规则是否在修炼体系中体现
                if world_rules.taboos and isinstance(world_rules.taboos, list):
                    taboos_count = len(world_rules.taboos)
                    # 修炼体系应该有对应的限制机制
                    if hasattr(cultivation, 'breakthrough_restrictions'):
                        restrictions = cultivation.breakthrough_restrictions or []
                        if len(restrictions) < taboos_count / 2:
                            results.append(ValidationResult(
                                is_valid=True,
                                severity=ValidationSeverity.INFO,
                                field="cultivation_system.breakthrough_restrictions",
                                message=f"世界规则定义了 {taboos_count} 个禁忌，但修炼体系的突破限制较少",
                                suggestion="考虑在修炼体系中添加更多与禁忌相关的突破限制",
                            ))

        except ImportError:
            # 模型可能尚未完全实现，跳过检查
            pass

        # 检查 M07 势力与 M04 修炼体系的关联
        try:
            from src.models.foundation import Faction

            faction_result = await self.db.execute(
                select(Faction).where(
                    Faction.project_id == project_id
                )
            )
            scalars_result = await faction_result.scalars()

            factions = await scalars_result.all()

            if factions and cultivation:
                # 检查势力境界是否在修炼体系的境界范围内
                if hasattr(cultivation, 'realms') and cultivation.realms:
                    max_realm_level = len(cultivation.realms)
                    for faction in factions:
                        if hasattr(faction, 'power_level') and faction.power_level:
                            if faction.power_level > max_realm_level:
                                results.append(ValidationResult(
                                    is_valid=False,
                                    severity=ValidationSeverity.WARNING,
                                    field=f"factions.{faction.name}",
                                    message=f"势力 '{faction.name}' 的力量等级 ({faction.power_level}) 超过了修炼体系的最高境界 ({max_realm_level})",
                                    suggestion="调整势力的力量等级或扩展修炼体系的境界",
                                ))

        except (ImportError, AttributeError):
            pass

        # 检查 M05 金手指与 M04 修炼体系的兼容性
        try:
            from src.models.foundation import GoldenFinger

            gf_result = await self.db.execute(
                select(GoldenFinger).where(
                    GoldenFinger.project_id == project_id
                )
            )
            golden_finger = await gf_result.scalar_one_or_none()

            if golden_finger and cultivation:
                # 检查金手指的成长机制是否与修炼体系匹配
                if golden_finger.growth_mechanism == "阶梯" and hasattr(cultivation, 'realms'):
                    if not cultivation.realms or len(cultivation.realms) < 5:
                        results.append(ValidationResult(
                            is_valid=True,
                            severity=ValidationSeverity.INFO,
                            field="golden_finger.growth_mechanism",
                            message="金手指使用阶梯式成长，但修炼体系的境界较少",
                            suggestion="考虑增加更多境界以配合阶梯式成长",
                        ))

                # 检查金手指觉醒条件是否合理
                if golden_finger.awakening_condition:
                    condition_len = len(golden_finger.awakening_condition)
                    if condition_len < 10:
                        results.append(ValidationResult(
                            is_valid=True,
                            severity=ValidationSeverity.INFO,
                            field="golden_finger.awakening_condition",
                            message=f"金手指觉醒条件描述较短 ({condition_len} 字)",
                            suggestion="建议提供更详细的觉醒条件以增强故事张力",
                        ))

        except (ImportError, AttributeError):
            pass

        return results

    async def calculate_data_quality_score(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """
        计算项目数据质量评分。

        Args:
            project_id: 项目 ID

        Returns:
            包含质量评分的字典
        """
        scores = {
            "completeness": 0.0,  # 完整性得分
            "consistency": 0.0,   # 一致性得分
            "richness": 0.0,      # 丰富度得分
            "overall": 0.0,       # 综合得分
            "details": {},
        }

        # 检查各引擎数据是否存在
        engine_status = {
            "M01": False,  # 项目定位
            "M02": False,  # 故事母题
            "M03": False,  # 世界规则
            "M04": False,  # 修炼体系
            "M05": False,  # 金手指
            "M06": False,  # 功法法宝
            "M07": False,  # 势力结构
        }

        try:
            from src.models.foundation import (
                ProjectPositioning, StoryTheme, WorldRules,
                CultivationSystem, GoldenFinger, Artifacts, Faction
            )

            # 检查 M01
            result = await self.db.execute(
                select(ProjectPositioning).where(
                    ProjectPositioning.project_id == project_id
                )
            )
            engine_status["M01"] = (await result.scalar_one_or_none()) is not None

            # 检查 M02
            result = await self.db.execute(
                select(StoryTheme).where(
                    StoryTheme.project_id == project_id
                )
            )
            engine_status["M02"] = (await result.scalar_one_or_none()) is not None

            # 检查 M03
            result = await self.db.execute(
                select(WorldRules).where(
                    WorldRules.project_id == project_id
                )
            )
            engine_status["M03"] = (await result.scalar_one_or_none()) is not None

            # 检查 M04
            result = await self.db.execute(
                select(CultivationSystem).where(
                    CultivationSystem.project_id == project_id
                )
            )
            engine_status["M04"] = (await result.scalar_one_or_none()) is not None

            # 检查 M05
            result = await self.db.execute(
                select(GoldenFinger).where(
                    GoldenFinger.project_id == project_id
                )
            )
            engine_status["M05"] = (await result.scalar_one_or_none()) is not None

            # 检查 M06
            result = await self.db.execute(
                select(Artifacts).where(
                    Artifacts.project_id == project_id
                )
            )
            engine_status["M06"] = (await result.scalar_one_or_none()) is not None

            # 检查 M07
            result = await self.db.execute(
                select(Faction).where(
                    Faction.project_id == project_id
                )
            )
            scalars_result = await result.scalars()

            m07_result = await scalars_result.all()
            engine_status["M07"] = len(m07_result) > 0

        except ImportError:
            pass

        # 计算完整性得分
        completed = sum(1 for status in engine_status.values() if status)
        scores["completeness"] = completed / len(engine_status) * 100
        scores["details"]["completeness"] = {
            "completed_engines": completed,
            "total_engines": len(engine_status),
            "engine_status": engine_status,
        }

        # 计算一致性得分（基于跨引擎验证结果）
        consistency_results = await self.validate_cross_engine_consistency(project_id)
        error_count = sum(1 for r in consistency_results if r.severity == ValidationSeverity.ERROR)
        warning_count = sum(1 for r in consistency_results if r.severity == ValidationSeverity.WARNING)
        total_issues = len(consistency_results)

        if total_issues == 0:
            scores["consistency"] = 100.0
        else:
            # 每个错误扣 20 分，每个警告扣 5 分
            scores["consistency"] = max(0, 100 - error_count * 20 - warning_count * 5)

        scores["details"]["consistency"] = {
            "error_count": error_count,
            "warning_count": warning_count,
            "issues": [r.to_dict() for r in consistency_results],
        }

        # 计算丰富度得分
        richness_score = 0.0
        richness_details = {}

        if engine_status["M04"]:
            # 检查修炼体系的丰富度
            try:
                from src.models.foundation import CultivationSystem
                result = await self.db.execute(
                    select(CultivationSystem).where(
                        CultivationSystem.project_id == project_id
                    )
                )
                cultivation = await result.scalar_one_or_none()
                if cultivation and hasattr(cultivation, 'realms'):
                    realm_count = len(cultivation.realms) if cultivation.realms else 0
                    richness_score += min(realm_count * 5, 25)  # 最多 25 分
                    richness_details["cultivation_realms"] = realm_count
            except (ImportError, AttributeError):
                pass

        if engine_status["M06"]:
            # 检查功法法宝的丰富度
            try:
                from src.models.foundation import Artifacts
                result = await self.db.execute(
                    select(Artifacts).where(
                        Artifacts.project_id == project_id
                    )
                )
                artifacts = await result.scalar_one_or_none()
                if artifacts:
                    technique_count = len(artifacts.techniques) if artifacts.techniques else 0
                    artifact_count = len(artifacts.artifacts) if artifacts.artifacts else 0
                    richness_score += min(technique_count * 3, 15)  # 最多 15 分
                    richness_score += min(artifact_count * 3, 15)  # 最多 15 分
                    richness_details["techniques"] = technique_count
                    richness_details["artifacts"] = artifact_count
            except (ImportError, AttributeError):
                pass

        if engine_status["M07"]:
            # 检查势力的丰富度
            try:
                from src.models.foundation import Faction
                result = await self.db.execute(
                    select(Faction).where(
                        Faction.project_id == project_id
                    )
                )
                scalars_result = await result.scalars()

                factions = await scalars_result.all()
                faction_count = len(factions)
                richness_score += min(faction_count * 5, 25)  # 最多 25 分
                richness_details["factions"] = faction_count
            except ImportError:
                pass

        scores["richness"] = min(richness_score, 100)
        scores["details"]["richness"] = richness_details

        # 计算综合得分
        scores["overall"] = (
            scores["completeness"] * 0.3 +
            scores["consistency"] * 0.4 +
            scores["richness"] * 0.3
        )

        return scores

    async def validate_m04_naming_conventions(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M04 境界命名规范。

        检查境界名称是否符合常见的命名模式。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        if "realms" not in input_data:
            return results

        realms = input_data["realms"]
        if not isinstance(realms, list):
            return results

        # 常见的境界命名模式
        naming_patterns = {
            "数字递进": ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"],
            "天干": ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"],
            "五行": ["金", "木", "水", "火", "土"],
            "方位": ["东", "南", "西", "北", "中"],
            "层级": ["初", "中", "高", "巅峰", "圆满"],
        }

        # 检查境界名称的连续性
        realm_names = [r.get("name", "") for r in realms if isinstance(r, dict)]

        # 检查是否有明显的命名模式
        for pattern_name, pattern_chars in naming_patterns.items():
            matches = sum(1 for name in realm_names if any(c in name for c in pattern_chars))
            if matches >= len(realm_names) * 0.6:
                results.append(ValidationResult(
                    is_valid=True,
                    severity=ValidationSeverity.INFO,
                    field="realms",
                    message=f"检测到境界命名可能使用了 '{pattern_name}' 模式",
                    suggestion="确保境界命名清晰且有递进关系",
                ))
                break

        # 检查境界长度是否合理
        for i, realm in enumerate(realm_names):
            if len(realm) > 10:
                results.append(ValidationResult(
                    is_valid=True,
                    severity=ValidationSeverity.INFO,
                    field=f"realms[{i}].name",
                    message=f"第 {i+1} 个境界名称较长: '{realm}'",
                    suggestion="较长的境界名称可能影响阅读体验",
                ))

        return results

    async def validate_m07_relationship_graph(
        self,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> list[ValidationResult]:
        """
        验证 M07 势力关系图的合理性。

        Args:
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            验证结果列表
        """
        results = []

        if "factions" not in input_data or "relationship_matrix" not in input_data:
            return results

        factions = input_data["factions"]
        matrix = input_data["relationship_matrix"]

        if not isinstance(factions, list) or not isinstance(matrix, dict):
            return results

        faction_names = [f.get("name", "") for f in factions if isinstance(f, dict)]

        # 检查关系矩阵的对称性
        asymmetric_pairs = []
        for faction_a, relations in matrix.items():
            if faction_a not in faction_names:
                continue
            if not isinstance(relations, dict):
                continue
            for faction_b, relation in relations.items():
                if faction_b not in faction_names:
                    continue
                if faction_b in matrix:
                    reverse_relation = matrix[faction_b].get(faction_a)
                    if reverse_relation and reverse_relation != relation:
                        asymmetric_pairs.append((faction_a, faction_b, relation, reverse_relation))

        if asymmetric_pairs:
            results.append(ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.INFO,
                field="relationship_matrix",
                message=f"发现 {len(asymmetric_pairs)} 对非对称势力关系",
                suggestion="非对称关系可能是有意设计（如 A 帮 B 但 B 不帮 A），请确认是否符合预期",
            ))

        # 检查是否有孤立势力（没有任何关系）
        faction_in_matrix = set()
        for faction_a in matrix.keys():
            faction_in_matrix.add(faction_a)
            if isinstance(matrix[faction_a], dict):
                faction_in_matrix.update(matrix[faction_a].keys())

        isolated = [f for f in faction_names if f not in faction_in_matrix]
        if isolated:
            results.append(ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.WARNING,
                field="factions",
                message=f"发现孤立势力: {', '.join(isolated)}",
                suggestion="孤立势力没有任何关系定义，考虑添加关系或从关系矩阵中移除",
            ))

        # 检查敌对势力数量是否合理
        enemy_counts = {}
        for faction_a, relations in matrix.items():
            if not isinstance(relations, dict):
                continue
            enemy_count = sum(1 for r in relations.values() if r == "敌对")
            enemy_counts[faction_a] = enemy_count

        max_enemies = max(enemy_counts.values()) if enemy_counts else 0
        if max_enemies > len(faction_names) / 2:
            results.append(ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.INFO,
                field="relationship_matrix",
                message=f"某些势力的敌对数量较多 (最多 {max_enemies} 个)",
                suggestion="过多的敌对关系可能导致势力过于孤立",
            ))

        return results

    async def validate_and_raise(
        self,
        engine_id: str,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> None:
        """
        验证输入并在发现错误时抛出异常。

        Args:
            engine_id: 引擎 ID
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Raises:
            AppException: 当验证失败时
        """
        validation_map = {
            "engine.project-positioning": self.validate_m01_project_positioning,
            "engine.story-theme": self.validate_m02_story_theme,
            "engine.world-rules": self.validate_m03_world_rules,
            "engine.cultivation-system": self.validate_m04_cultivation_system,
            "engine.golden-finger": self.validate_m05_golden_finger,
            "engine.artifacts": self.validate_m06_artifacts,
            "engine.faction": self.validate_m07_faction,
        }

        # 深度验证映射（在基础验证之后执行）
        deep_validation_map = {
            "engine.cultivation-system": self.validate_m04_naming_conventions,
            "engine.faction": self.validate_m07_relationship_graph,
        }

        validator = validation_map.get(engine_id)
        if validator:
            validation_results = await validator(input_data, project_id)
        else:
            validation_results = []

        # 执行深度验证
        deep_validator = deep_validation_map.get(engine_id)
        if deep_validator:
            deep_results = await deep_validator(input_data, project_id)
            validation_results.extend(deep_results)

        # 过滤出错误级别的结果
        errors = [r for r in validation_results if r.severity == ValidationSeverity.ERROR]

        if errors:
            error_messages = [f"{r.field}: {r.message}" for r in errors]
            raise AppException(
                code=ErrorCode.VALIDATION_ERROR,
                message=f"输入验证失败:\n" + "\n".join(error_messages),
            )

    async def validate_with_warnings(
        self,
        engine_id: str,
        input_data: dict[str, Any],
        project_id: str | None = None,
    ) -> dict[str, Any]:
        """
        验证输入并返回包含警告的完整结果。

        Args:
            engine_id: 引擎 ID
            input_data: 输入数据
            project_id: 项目 ID（可选）

        Returns:
            包含 errors, warnings, info 的字典
        """
        validation_map = {
            "engine.project-positioning": self.validate_m01_project_positioning,
            "engine.story-theme": self.validate_m02_story_theme,
            "engine.world-rules": self.validate_m03_world_rules,
            "engine.cultivation-system": self.validate_m04_cultivation_system,
            "engine.golden-finger": self.validate_m05_golden_finger,
            "engine.artifacts": self.validate_m06_artifacts,
            "engine.faction": self.validate_m07_faction,
        }

        deep_validation_map = {
            "engine.cultivation-system": self.validate_m04_naming_conventions,
            "engine.faction": self.validate_m07_relationship_graph,
        }

        validator = validation_map.get(engine_id)
        if validator:
            validation_results = await validator(input_data, project_id)
        else:
            validation_results = []

        deep_validator = deep_validation_map.get(engine_id)
        if deep_validator:
            deep_results = await deep_validator(input_data, project_id)
            validation_results.extend(deep_results)

        return {
            "errors": [r.to_dict() for r in validation_results if r.severity == ValidationSeverity.ERROR],
            "warnings": [r.to_dict() for r in validation_results if r.severity == ValidationSeverity.WARNING],
            "info": [r.to_dict() for r in validation_results if r.severity == ValidationSeverity.INFO],
            "is_valid": all(r.severity != ValidationSeverity.ERROR for r in validation_results),
        }


# 便捷函数
async def validate_foundation_input(
    engine_id: str,
    input_data: dict[str, Any],
    project_id: str | None = None,
    db: AsyncSession | None = None,
) -> list[ValidationResult]:
    """
    验证基础设定引擎的输入。

    Args:
        engine_id: 引擎 ID
        input_data: 输入数据
        project_id: 项目 ID（可选）
        db: 数据库会话

    Returns:
        验证结果列表
    """
    if db is None:
        from src.db.session import get_session
        async for session in get_session():
            service = FoundationValidatorService(session)
            return await service.validate_and_raise(engine_id, input_data, project_id)
    else:
        service = FoundationValidatorService(db)
        return await service.validate_and_raise(engine_id, input_data, project_id)
