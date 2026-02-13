"""测试引擎输出契约验证。"""

import pytest
from pydantic import ValidationError

from src.schemas.engine_contracts import (
    # M01
    M01ProjectPositioningOutput,
    TargetAudience,
    RestrictionZone,
    StyleTemplate,
    QualityConstraints,
    # M02
    M02StoryThemeOutput,
    # M03
    M03WorldViewOutput,
    WorldRule,
    Geography,
    PowerSystem,
    # M04
    M04CultivationSystemOutput,
    CultivationLevel,
    CultivationMethod,
    # M05
    M05GoldenFingerOutput,
    GoldenFingerAbility,
    # M06
    M06ArtifactsOutput,
    Artifact,
    # M07
    M07FactionsOutput,
    Faction,
    PowerStructure,
    # M08
    M08TimelineOutput,
    TimelineEvent,
    # M09
    M09VolumeStructureOutput,
    Volume,
    # M10
    M10CharacterStateOutput,
    CharacterAttribute,
    CharacterRelationship,
    # M11
    M11ForeshadowingSystemOutput,
    Foreshadowing,
    # M12
    M12ChapterSpecOutput,
    ChapterCharacterRequirement,
    ChapterPlotRequirement,
    # M13
    M13ChapterGenerationOutput,
    # M14
    M14QualityReviewOutput,
    QualityDimensionScores,
    QualityIssue,
    ViolatedRule,
    # 验证工具
    EngineOutputValidator,
    validate_engine_output,
)


class TestM01Contract:
    """测试 M01 项目定位引擎输出契约。"""

    def test_valid_m01_output(self):
        """测试有效的 M01 输出。"""
        data = {
            "target_audience": {
                "age_range": "18-35",
                "gender_preference": "男女均衡",
                "interests": ["玄幻", "修仙", "升级流"],
                "reading_habits": {"frequency": "daily", "words_per_session": 5000},
            },
            "restrictions": [
                {
                    "zone_type": "content",
                    "description": "禁止过度暴力描写",
                    "severity": "forbidden",
                    "examples": ["详细描写酷刑"],
                }
            ],
            "style_template": {
                "narrative_style": "第三人称限制视角",
                "dialogue_style": "口语化",
                "description_style": "细腻",
                "pacing_preference": "适中",
            },
            "quality_constraints": {
                "min_chapter_words": 2000,
                "max_chapter_words": 5000,
            },
        }

        output = M01ProjectPositioningOutput(**data)
        assert output.target_audience.age_range == "18-35"
        assert len(output.restrictions) == 1
        assert output.style_template.narrative_style == "第三人称限制视角"

    def test_invalid_m01_output_missing_field(self):
        """测试缺少必填字段的 M01 输出。"""
        data = {
            "target_audience": {},
            "restrictions": [],
            "style_template": {},
            "quality_constraints": {},
        }

        with pytest.raises(ValidationError):
            M01ProjectPositioningOutput(**data)

    def test_m01_validator(self):
        """测试 M01 验证器。"""
        valid_data = {
            "target_audience": {
                "age_range": "18-35",
                "gender_preference": "男女均衡",
            },
            "restrictions": [],
            "style_template": {
                "narrative_style": "第三人称",
                "dialogue_style": "口语化",
                "description_style": "细腻",
                "pacing_preference": "适中",
            },
            "quality_constraints": {},
        }

        result = EngineOutputValidator.validate_m01_output(valid_data)
        assert result.is_valid is True
        assert len(result.errors) == 0


class TestM02Contract:
    """测试 M02 故事主题引擎输出契约。"""

    def test_valid_m02_output(self):
        """测试有效的 M02 输出。"""
        data = {
            "theme_main": "成长逆袭",
            "theme_sub": ["友情", "爱情", "冒险"],
            "core_conflict": "主角与反派的生存竞争",
            "story_tone": "热血",
            "emotional_arc": "从弱小到强大",
            "thematic_elements": ["修炼升级", "探险", "友情"],
        }

        output = M02StoryThemeOutput(**data)
        assert output.theme_main == "成长逆袭"
        assert len(output.theme_sub) == 3

    def test_invalid_story_tone(self):
        """测试无效的故事基调。"""
        data = {
            "theme_main": "测试",
            "core_conflict": "测试冲突",
            "story_tone": "invalid_tone",
        }

        with pytest.raises(ValidationError):
            M02StoryThemeOutput(**data)


class TestM03Contract:
    """测试 M03 世界观引擎输出契约。"""

    def test_valid_m03_output(self):
        """测试有效的 M03 输出。"""
        data = {
            "world_overview": "一个充满灵气的修仙世界，天地间灵气充裕，万物皆可修仙成道。" * 3,  # 增加长度以满足 50 字符要求
            "world_rules": [
                {
                    "rule_id": "rule-1",
                    "name": "灵气规则",
                    "description": "天地间充满灵气",
                    "constraints": ["需要灵根才能修炼"],
                }
            ],
            "geography": [
                {
                    "location_id": "loc-1",
                    "name": "东域",
                    "location_type": "continent",
                    "features": ["资源丰富"],
                }
            ],
            "power_system": {
                "system_name": "修仙体系",
                "levels": ["炼气", "筑基", "金丹", "元婴"],
            },
        }

        output = M03WorldViewOutput(**data)
        assert output.world_overview == "一个充满灵气的修仙世界"
        assert len(output.world_rules) == 1
        assert len(output.power_system.levels) == 4


class TestM04Contract:
    """测试 M04 修炼体系引擎输出契约。"""

    def test_valid_m04_output(self):
        """测试有效的 M04 输出。"""
        data = {
            "cultivation_levels": [
                {
                    "level_name": "炼气期",
                    "rank": 1,
                    "characteristics": "初入修仙",
                    "breakthrough_requirements": ["吸收足够灵气"],
                },
                {
                    "level_name": "筑基期",
                    "rank": 2,
                    "characteristics": "筑基成功",
                    "breakthrough_requirements": ["突破瓶颈"],
                },
                {
                    "level_name": "金丹期",
                    "rank": 3,
                    "characteristics": "结成金丹",
                    "breakthrough_requirements": ["凝练金丹"],
                },
            ],
            "cultivation_methods": {
                "method-1": {
                    "method_id": "method-1",
                    "name": "基础功法",
                    "method_type": "auxiliary",
                }
            },
            "cultivation_resources": {
                "spirit_stones": {"name": "灵石", "rarity": "common"},
            },
        }

        output = M04CultivationSystemOutput(**data)
        assert len(output.cultivation_levels) == 1
        assert "method-1" in output.cultivation_methods


class TestM05Contract:
    """测试 M05 金手指引擎输出契约。"""

    def test_valid_m05_output(self):
        """测试有效的 M05 输出。"""
        data = {
            "golden_finger_type": "system",
            "description": "一个神秘的帮助系统",
            "abilities": [
                {
                    "ability_id": "ability-1",
                    "name": "数据分析",
                    "description": "可以分析各种数据",
                    "power_level": "strong",
                }
            ],
        }

        output = M05GoldenFingerOutput(**data)
        assert output.golden_finger_type == "system"
        assert len(output.abilities) == 1


class TestM08Contract:
    """测试 M08 时间轴引擎输出契约。"""

    def test_valid_m08_output(self):
        """测试有效的 M08 输出。"""
        data = {
            "timelineId": "timeline-1",
            "total_chapters": 100,
            "events": [
                {
                    "event_id": "event-1",
                    "chapter": 1,
                    "title": "主角穿越",
                    "summary": "主角穿越到修仙世界",
                    "impact_level": "critical",
                },
                {
                    "event_id": "event-2",
                    "chapter": 5,
                    "title": "初次修炼",
                    "summary": "主角开始修炼",
                    "impact_level": "major",
                },
            ],
        }

        output = M08TimelineOutput(**data)
        assert len(output.events) == 2
        assert output.events[0].chapter == 1

    def test_invalid_chapter_order(self):
        """测试章节顺序验证。"""
        data = {
            "timelineId": "timeline-1",
            "total_chapters": 100,
            "events": [
                {
                    "event_id": "event-1",
                    "chapter": 5,
                    "title": "测试",
                    "summary": "测试",
                    "impact_level": "major",
                },
                {
                    "event_id": "event-2",
                    "chapter": 1,  # 顺序错误
                    "title": "测试",
                    "summary": "测试",
                    "impact_level": "major",
                },
            ],
        }

        with pytest.raises(ValidationError, match="章节号顺序排列"):
            M08TimelineOutput(**data)


class TestM09Contract:
    """测试 M09 分卷结构引擎输出契约。"""

    def test_valid_m09_output(self):
        """测试有效的 M09 输出。"""
        data = {
            "structure_id": "structure-1",
            "volumes": [
                {
                    "volumeNumber": 1,
                    "title": "第一卷：初入修仙",
                    "start_chapter": 1,
                    "end_chapter": 50,
                },
                {
                    "volumeNumber": 2,
                    "title": "第二卷：宗门生活",
                    "start_chapter": 51,
                    "end_chapter": 100,
                },
            ],
            "total_volumes": 2,
            "total_estimated_words": 300000,
        }

        output = M09VolumeStructureOutput(**data)
        assert len(output.volumes) == 2
        assert output.volumes[0].end_chapter + 1 == output.volumes[1].start_chapter

    def test_invalid_volume_sequence(self):
        """测试卷册连续性验证。"""
        data = {
            "structure_id": "structure-1",
            "volumes": [
                {
                    "volumeNumber": 1,
                    "title": "第一卷",
                    "start_chapter": 1,
                    "end_chapter": 50,
                },
                {
                    "volumeNumber": 2,
                    "title": "第二卷",
                    "start_chapter": 60,  # 不连续
                    "end_chapter": 100,
                },
            ],
            "total_volumes": 2,
            "total_estimated_words": 300000,
        }

        with pytest.raises(ValidationError, match="章节不连续"):
            M09VolumeStructureOutput(**data)


class TestM12Contract:
    """测试 M12 章节规格引擎输出契约。"""

    def test_valid_m12_output(self):
        """测试有效的 M12 输出。"""
        data = {
            "spec_id": "spec-1",
            "chapterNumber": 1,
            "title": "第一章：穿越",
            "target_word_count": 3000,
            "plot_requirements": [
                {
                    "plot_point_id": "plot-1",
                    "description": "主角穿越到修仙世界",
                    "priority": "mandatory",
                    "target_position": "opening",
                }
            ],
            "required_characters": [
                {
                    "characterId": "char-1",
                    "role": "protagonist",
                }
            ],
            "conflict_level": "high",
            "pacing": "moderate",
        }

        output = M12ChapterSpecOutput(**data)
        assert output.chapter_number == 1
        assert output.conflict_level == "high"
        assert len(output.plot_requirements) == 1


class TestM14Contract:
    """测试 M14 质量审核引擎输出契约。"""

    def test_valid_m14_output(self):
        """测试有效的 M14 输出。"""
        data = {
            "review_id": "review-1",
            "chapterNumber": 1,
            "overallScore": 85.0,
            "dimension_scores": {
                "coherence": 80.0,
                "character_consistency": 90.0,
                "plot_continuity": 85.0,
                "writing_quality": 88.0,
                "pacing": 82.0,
            },
            "issues": [],
            "violated_rules": [],
            "suggestions": ["可以增加更多细节描写"],
            "is_passed": True,
            "needs_rewrite": False,
        }

        output = M14QualityReviewOutput(**data)
        assert output.overall_score == 85.0
        assert output.is_passed is True
        assert output.dimension_scores.coherence == 80.0


class TestEngineOutputValidator:
    """测试引擎输出验证器。"""

    def test_validate_all_engines(self):
        """测试所有引擎的验证器。"""
        # M01
        m01_data = {
            "target_audience": {
                "age_range": "18-35",
                "gender_preference": "男女均衡",
            },
            "restrictions": [],
            "style_template": {
                "narrative_style": "第三人称",
                "dialogue_style": "口语化",
                "description_style": "细腻",
                "pacing_preference": "适中",
            },
            "quality_constraints": {},
        }
        result = EngineOutputValidator.validate_m01_output(m01_data)
        assert result.is_valid is True

        # M02
        m02_data = {
            "theme_main": "测试",
            "core_conflict": "测试",
            "story_tone": "热血",
            "emotional_arc": "从弱小到强大",  # 添加缺失的必填字段
        }
        result = EngineOutputValidator.validate_m02_output(m02_data)
        assert result.is_valid is True

        # M14
        m14_data = {
            "review_id": "review-1",
            "chapterNumber": 1,
            "overallScore": 85.0,
            "dimension_scores": {
                "coherence": 80.0,
                "character_consistency": 90.0,
                "plot_continuity": 85.0,
                "writing_quality": 88.0,
                "pacing": 82.0,
            },
            "is_passed": True,
        }
        result = EngineOutputValidator.validate_m14_output(m14_data)
        assert result.is_valid is True

    def test_validate_with_errors(self):
        """测试带错误的验证。"""
        invalid_data = {
            "invalid_field": "value",
        }

        result = EngineOutputValidator.validate_m01_output(invalid_data)
        assert result.is_valid is False
        assert len(result.errors) > 0


class TestValidateEngineOutput:
    """测试统一的引擎输出验证函数。"""

    def test_valid_engine_output(self):
        """测试有效输出的统一验证。"""
        m02_data = {
            "theme_main": "测试",
            "core_conflict": "测试",
            "story_tone": "热血",
            "emotional_arc": "从弱小到强大",  # 添加缺失的必填字段
        }

        result = validate_engine_output("engine.story-theme", m02_data)
        assert result.is_valid is True

    def test_unknown_engine_id(self):
        """测试未知引擎 ID。"""
        result = validate_engine_output("engine.unknown", {})
        assert result.is_valid is False
        assert "未知的引擎 ID" in result.errors[0]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
