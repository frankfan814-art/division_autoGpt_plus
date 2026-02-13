"""引擎输出契约定义 - 为所有引擎提供类型安全的输出契约。

本模块定义了 M01-M14 所有引擎的输出契约 Pydantic 模型。
这些契约确保：
1. 类型安全：引擎输出符合预定义的结构
2. 数据验证：自动验证输出数据的合法性
3. 文档化：清晰的字段定义和约束
4. IDE 支持：自动补全和类型检查
"""

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# 基础契约模型
# =============================================================================

class EngineOutputContract(BaseModel):
    """引擎输出契约基类。"""

    class Config:
        """Pydantic 配置。"""
        # 允许字段别名
        populate_by_name = True
        # 验证赋值
        validate_assignment = True
        # 使用枚举值而不是名称
        use_enum_values = True


class ValidationResult(BaseModel):
    """验证结果。"""

    is_valid: bool = Field(..., description="是否有效")
    errors: list[str] = Field(default_factory=list, description="错误列表")
    warnings: list[str] = Field(default_factory=list, description="警告列表")


# =============================================================================
# M01: 项目定位引擎输出契约
# =============================================================================

class TargetAudience(EngineOutputContract):
    """目标受众画像。"""

    age_range: str = Field(..., description="年龄范围，如 18-35")
    gender_preference: str = Field(..., description="性别偏好，如 男女均衡/偏向男性/偏向女性")
    interests: list[str] = Field(default_factory=list, description="兴趣标签")
    reading_habits: dict[str, Any] = Field(default_factory=dict, description="阅读习惯")
    expected_update_frequency: str = Field(default="每日更新", description="期望更新频率")


class RestrictionZone(EngineOutputContract):
    """内容禁区。"""

    zone_type: Literal["content", "theme", "style", "other"] = Field(..., description="禁区类型")
    description: str = Field(..., min_length=1, description="禁区描述")
    severity: Literal["forbidden", "cautionary"] = Field(..., description="严重程度")
    examples: list[str] = Field(default_factory=list, description="示例")


class StyleTemplate(EngineOutputContract):
    """风格模板。"""

    narrative_style: str = Field(..., description="叙事风格，如 第三人称限制视角")
    dialogue_style: str = Field(..., description="对话风格，如 口语化/古风")
    description_style: str = Field(..., description="描写风格，如 细腻/简洁")
    pacing_preference: str = Field(..., description="节奏偏好，如 适中/偏快/偏慢")
    tone: str = Field(default="轻松幽默", description="整体基调")


class QualityConstraints(EngineOutputContract):
    """质量约束。"""

    min_chapter_words: int = Field(default=2000, ge=500, description="最小章节字数")
    max_chapter_words: int = Field(default=5000, le=10000, description="最大章节字数")
    min_daily_words: int = Field(default=5000, ge=1000, description="最小日更新字数")
    consistency_rules: list[str] = Field(default_factory=list, description="一致性规则")
    forbidden_patterns: list[str] = Field(default_factory=list, description="禁止模式")


class M01ProjectPositioningOutput(EngineOutputContract):
    """M01 项目定位引擎输出契约。"""

    target_audience: TargetAudience = Field(..., description="目标受众")
    restrictions: list[RestrictionZone] = Field(..., description="内容禁区列表")
    style_template: StyleTemplate = Field(..., description="风格模板")
    quality_constraints: QualityConstraints = Field(..., description="质量约束")

    # 元信息
    output_version: str = Field(default="1.0", description="输出版本")
    generated_at: datetime = Field(default_factory=datetime.now, description="生成时间")


# =============================================================================
# M02: 故事主题引擎输出契约
# =============================================================================

class M02StoryThemeOutput(EngineOutputContract):
    """M02 故事主题引擎输出契约。"""

    # 主题定义
    theme_main: str = Field(..., min_length=1, description="主主题，如 成长逆袭")
    theme_sub: list[str] = Field(default_factory=list, description="副主题列表")
    core_conflict: str = Field(..., min_length=1, description="核心冲突，如 主角与反派的生存竞争")

    # 基调设定
    story_tone: Literal["轻松", "热血", "暗黑", "幽默", "严肃", "史诗"] = Field(
        ..., description="故事基调"
    )
    emotional_arc: str = Field(..., description="情感弧线")

    # 主题元素
    thematic_elements: list[str] = Field(
        default_factory=list,
        description="主题元素，如 修炼升级/探险/友情/爱情"
    )

    # 禁忌元素
    forbidden_themes: list[str] = Field(default_factory=list, description="禁忌主题")


# =============================================================================
# M03: 世界观引擎输出契约
# =============================================================================

class WorldRule(EngineOutputContract):
    """世界规则。"""

    rule_id: str = Field(..., description="规则 ID")
    name: str = Field(..., min_length=1, description="规则名称")
    description: str = Field(..., min_length=1, description="规则描述")
    constraints: list[str] = Field(default_factory=list, description="约束条件")
    penalties: list[str] = Field(default_factory=list, description="违反后果")


class Geography(EngineOutputContract):
    """地理设定。"""

    location_id: str = Field(..., description="地点 ID")
    name: str = Field(..., min_length=1, description="地点名称")
    location_type: Literal["continent", "country", "city", "secret_realm", "danger_zone"] = Field(
        ..., description="地点类型"
    )
    description: str | None = Field(None, description="地点描述")
    features: list[str] = Field(default_factory=list, description="特征列表")
    related_factions: list[str] = Field(default_factory=list, description="相关势力")


class PowerSystem(EngineOutputContract):
    """力量体系。"""

    system_name: str = Field(..., description="体系名称")
    levels: list[str] = Field(..., min_length=1, description="等级划分")
    source: str | None = Field(None, description="力量来源")
    limitations: list[str] = Field(default_factory=list, description="限制条件")
    breakthrough_methods: list[str] = Field(default_factory=list, description="突破方法")


class M03WorldViewOutput(EngineOutputContract):
    """M03 世界观引擎输出契约。"""

    world_overview: str = Field(..., min_length=50, description="世界概览")
    world_rules: list[WorldRule] = Field(..., description="世界规则列表")
    geography: list[Geography] = Field(..., description="地理设定列表")
    power_system: PowerSystem = Field(..., description="力量体系")

    # 时间设定
    timeline_start: str | None = Field(None, description="时间线起点")
    calendar_system: str | None = Field(None, description="历法系统")


# =============================================================================
# M04: 修炼体系引擎输出契约
# =============================================================================

class CultivationLevel(EngineOutputContract):
    """修炼等级。"""

    level_name: str = Field(..., description="等级名称")
    rank: int = Field(..., ge=1, description="等级排名")
    characteristics: str | None = Field(None, description="等级特征")
    breakthrough_requirements: list[str] = Field(default_factory=list, description="突破要求")
    typical_abilities: list[str] = Field(default_factory=list, description="典型能力")


class CultivationMethod(EngineOutputContract):
    """修炼功法。"""

    method_id: str = Field(..., description="功法 ID")
    name: str = Field(..., min_length=1, description="功法名称")
    method_type: Literal["attack", "defense", "auxiliary", "special"] = Field(
        ..., description="功法类型"
    )
    description: str | None = Field(None, description="描述")
    requirements: list[str] = Field(default_factory=list, description="修炼要求")
    effects: list[str] = Field(default_factory=list, description="修炼效果")


class M04CultivationSystemOutput(EngineOutputContract):
    """M04 修炼体系引擎输出契约。"""

    cultivation_levels: list[CultivationLevel] = Field(
        ..., min_length=3, description="修炼等级列表"
    )
    cultivation_methods: dict[str, CultivationMethod] = Field(
        ..., description="修炼功法字典 {method_id: method}"
    )
    cultivation_resources: dict[str, Any] = Field(
        ..., description="修炼资源 {resource_type: details}"
    )

    # 修炼约束
    cultivation_speed_factor: float = Field(default=1.0, ge=0.1, le=10.0, description="修炼速度系数")
    bottleneck_settings: list[str] = Field(default_factory=list, description="瓶颈设置")


# =============================================================================
# M05: 金手指引擎输出契约
# =============================================================================

class GoldenFingerAbility(EngineOutputContract):
    """金手指能力。"""

    ability_id: str = Field(..., description="能力 ID")
    name: str = Field(..., min_length=1, description="能力名称")
    description: str = Field(..., min_length=1, description="能力描述")
    unlock_condition: str | None = Field(None, description="解锁条件")
    power_level: Literal["weak", "medium", "strong", "godly"] = Field(
        ..., description="能力等级"
    )
    cooldown: str | None = Field(None, description="冷却时间")
    limitations: list[str] = Field(default_factory=list, description="限制条件")


class M05GoldenFingerOutput(EngineOutputContract):
    """M05 金手指引擎输出契约。"""

    golden_finger_type: Literal["system", "artifact", "bloodline", "knowledge", "other"] = Field(
        ..., description="金手指类型"
    )
    description: str = Field(..., min_length=1, description="金手指描述")
    origin: str | None = Field(None, description="来源说明")
    abilities: list[GoldenFingerAbility] = Field(..., min_length=1, description="能力列表")

    # 成长体系
    growth_system: dict[str, Any] | None = Field(None, description="成长体系")
    upgrade_requirements: list[str] = Field(default_factory=list, description="升级要求")


# =============================================================================
# M06: 法宝引擎输出契约
# =============================================================================

class Artifact(EngineOutputContract):
    """法宝。"""

    artifact_id: str = Field(..., description="法宝 ID")
    name: str = Field(..., min_length=1, description="法宝名称")
    artifact_type: Literal["weapon", "defense", "auxiliary", "consumable", "special"] = Field(
        ..., description="法宝类型"
    )
    rank: Literal["mortal", "earth", "heaven", "spiritual", "divine", "legendary"] = Field(
        ..., description="法宝等级"
    )
    description: str | None = Field(None, description="描述")
    abilities: list[str] = Field(default_factory=list, description="能力列表")
    owner: str | None = Field(None, description="持有者")


class M06ArtifactsOutput(EngineOutputContract):
    """M06 法宝引擎输出契约。"""

    artifacts: list[Artifact] = Field(..., description="法宝列表")
    artifact_categories: dict[str, list[str]] | None = Field(
        None, description="法宝分类 {category: artifact_ids}"
    )

    # 法宝规则
    refinement_rules: list[str] = Field(default_factory=list, description="炼制规则")
    usage_limitations: list[str] = Field(default_factory=list, description="使用限制")


# =============================================================================
# M07: 势力引擎输出契约
# =============================================================================

class Faction(EngineOutputContract):
    """势力。"""

    faction_id: str = Field(..., description="势力 ID")
    name: str = Field(..., min_length=1, description="势力名称")
    faction_type: Literal["sect", "family", "empire", "organization", "demon"] = Field(
        ..., description="势力类型"
    )
    description: str | None = Field(None, description="描述")
    strength_level: Literal["weak", "medium", "strong", "dominant"] = Field(
        ..., description="实力等级"
    )
    territory: list[str] = Field(default_factory=list, description="领土范围")
    key_members: list[str] = Field(default_factory=list, description="关键成员")
    relationships: dict[str, str] = Field(default_factory=dict, description="势力关系")


class PowerStructure(EngineOutputContract):
    """权力结构。"""

    hierarchy: list[dict[str, Any]] = Field(..., description="等级体系")
    authority_distribution: dict[str, Any] | None = Field(None, description="权力分配")
    decision_making: str | None = Field(None, description="决策机制")


class M07FactionsOutput(EngineOutputContract):
    """M07 势力引擎输出契约。"""

    factions: list[Faction] = Field(..., min_length=1, description="势力列表")
    power_structure: PowerStructure = Field(..., description="权力结构")

    # 势力关系
    faction_relationships: dict[str, dict[str, str]] = Field(
        default_factory=dict, description="势力关系网络"
    )


# =============================================================================
# M08: 时间轴引擎输出契约
# =============================================================================

class TimelineEvent(EngineOutputContract):
    """时间线事件。"""

    event_id: str = Field(..., description="事件 ID")
    chapter: int = Field(..., ge=1, description="所在章节号")
    title: str = Field(..., min_length=1, max_length=200, description="事件标题")
    summary: str = Field(..., min_length=1, max_length=1000, description="事件概要")

    impact_level: Literal["critical", "major", "minor", "background"] = Field(
        ..., description="影响级别"
    )

    participants: list[str] = Field(default_factory=list, description="参与角色")
    locations: list[str] = Field(default_factory=list, description="涉及地点")
    related_foreshadowing: list[str] = Field(default_factory=list, description="关联伏笔")


class M08TimelineOutput(EngineOutputContract):
    """M08 时间轴引擎输出契约。"""

    timeline_id: str = Field(..., description="时间线 ID")
    total_chapters: int = Field(..., ge=1, description="总章节数")
    events: list[TimelineEvent] = Field(..., min_length=1, description="事件列表")

    main_plot_points: list[str] = Field(default_factory=list, description="主线剧情点")
    subplot_points: list[str] = Field(default_factory=list, description="支线剧情点")

    @field_validator("events")
    @classmethod
    def validate_chapter_order(cls, v: list[TimelineEvent]) -> list[TimelineEvent]:
        """验证事件按章节顺序排列。"""
        chapters = [e.chapter for e in v]
        if chapters != sorted(chapters):
            raise ValueError("事件必须按章节号顺序排列")
        return v


# =============================================================================
# M09: 分卷结构引擎输出契约
# =============================================================================

class Volume(EngineOutputContract):
    """单个卷册结构。"""

    volume_number: int = Field(..., ge=1, description="卷号")
    title: str = Field(..., min_length=1, max_length=200, description="卷标题")
    description: str | None = Field(None, max_length=1000, description="卷描述")

    start_chapter: int = Field(..., ge=1, description="起始章节")
    end_chapter: int = Field(..., ge=1, description="结束章节")

    plot_summary: str | None = Field(None, max_length=2000, description="情节概要")
    main_conflict: str | None = Field(None, max_length=500, description="主要冲突")
    resolution: str | None = Field(None, max_length=500, description="结局概要")

    key_characters: list[str] = Field(default_factory=list, description="关键角色")
    key_locations: list[str] = Field(default_factory=list, description="关键地点")
    key_events: list[str] = Field(default_factory=list, description="关键事件")
    foreshadowing: list[str] = Field(default_factory=list, description="伏笔")

    estimated_words: int | None = Field(None, ge=0, description="预估字数")

    @field_validator("end_chapter")
    @classmethod
    def validate_chapter_range(cls, v: int, info: Any) -> int:
        """验证章节范围。"""
        if "start_chapter" in info.data and v < info.data["start_chapter"]:
            raise ValueError("结束章节不能小于起始章节")
        return v


class M09VolumeStructureOutput(EngineOutputContract):
    """M09 分卷结构引擎输出契约。"""

    structure_id: str = Field(..., description="结构 ID")
    volumes: list[Volume] = Field(..., min_length=1, description="卷册列表")

    total_volumes: int = Field(..., ge=1, description="总卷数")
    total_estimated_words: int = Field(..., ge=0, description="总预估字数")

    structure_notes: str | None = Field(None, max_length=2000, description="结构说明")

    @field_validator("volumes")
    @classmethod
    def validate_volume_sequence(cls, v: list[Volume]) -> list[Volume]:
        """验证卷册连续性。"""
        for i in range(len(v) - 1):
            if v[i].end_chapter + 1 != v[i + 1].start_chapter:
                raise ValueError(f"卷册 {i + 1} 和 {i + 2} 之间章节不连续")
        return v


# =============================================================================
# M10: 人物状态机引擎输出契约
# =============================================================================

class CharacterAttribute(EngineOutputContract):
    """角色属性。"""

    cultivation_level: str | None = Field(None, description="修炼等级")
    health: int | None = Field(None, ge=0, le=100, description="健康值")
    mood: str | None = Field(None, description="情绪状态")
    wealth_level: str | None = Field(None, description="财富等级")
    social_status: str | None = Field(None, description="社会地位")


class CharacterRelationship(EngineOutputContract):
    """角色关系。"""

    target_character: str = Field(..., description="目标角色")
    relationship_type: Literal["ally", "enemy", "neutral", "family", "romantic"] = Field(
        ..., description="关系类型"
    )
    intensity: int = Field(..., ge=0, le=10, description="关系强度")
    description: str | None = Field(None, description="关系描述")


class M10CharacterStateOutput(EngineOutputContract):
    """M10 人物状态机引擎输出契约。"""

    character_id: str = Field(..., description="角色 ID")
    character_name: str = Field(..., min_length=1, max_length=100, description="角色名称")
    current_chapter: int = Field(..., ge=1, description="当前章节")

    attributes: CharacterAttribute = Field(..., description="角色属性")
    relationships: list[CharacterRelationship] = Field(default_factory=list, description="角色关系")

    active_goals: list[str] = Field(default_factory=list, description="当前目标")
    internal_conflicts: list[str] = Field(default_factory=list, description="内心冲突")
    character_arc_position: str | None = Field(None, description="角色弧光位置")

    # 状态变化
    location: str | None = Field(None, description="当前位置")
    health_status: str | None = Field(None, description="健康状态")
    inventory: list[str] = Field(default_factory=list, description="物品栏")


# =============================================================================
# M11: 伏笔系统引擎输出契约
# =============================================================================

class Foreshadowing(EngineOutputContract):
    """单个伏笔。"""

    foreshadowing_id: str = Field(..., description="伏笔 ID")
    title: str = Field(..., min_length=1, max_length=200, description="伏笔标题")
    description: str = Field(..., min_length=1, max_length=1000, description="伏笔描述")

    plant_chapter: int = Field(..., ge=1, description="埋设章节")
    resolution_chapter: int | None = Field(None, ge=1, description="回收章节")

    status: Literal["planted", "developing", "resolved", "abandoned"] = Field(
        ..., description="伏笔状态"
    )
    importance_level: Literal["critical", "major", "minor"] = Field(
        ..., description="重要级别"
    )

    related_characters: list[str] = Field(default_factory=list, description="相关角色")
    related_factions: list[str] = Field(default_factory=list, description="相关势力")

    hints: list[str] = Field(default_factory=list, description="伏笔线索")


class M11ForeshadowingSystemOutput(EngineOutputContract):
    """M11 伏笔系统引擎输出契约。"""

    system_id: str = Field(..., description="系统 ID")
    foreshadowings: list[Foreshadowing] = Field(..., description="伏笔列表")

    total_count: int = Field(..., ge=0, description="总数量")
    critical_count: int = Field(..., ge=0, description="关键伏笔数量")

    resolution_plan: str | None = Field(None, max_length=2000, description="回收计划")


# =============================================================================
# M12: 章节规格引擎输出契约
# =============================================================================

class ChapterCharacterRequirement(EngineOutputContract):
    """章节角色要求。"""

    character_id: str = Field(..., description="角色 ID")
    role: Literal["protagonist", "antagonist", "supporting", "minor"] = Field(
        ..., description="角色定位"
    )
    appearance_note: str | None = Field(None, description="出场说明")
    state_changes: dict[str, Any] = Field(default_factory=dict, description="状态变化")


class ChapterPlotRequirement(EngineOutputContract):
    """章节情节点要求。"""

    plot_point_id: str = Field(..., description="情节点 ID")
    description: str = Field(..., description="情节点描述")

    priority: Literal["mandatory", "important", "optional"] = Field(..., description="优先级")

    target_position: Literal["opening", "middle", "climax", "ending"] = Field(
        ..., description="目标章节位置"
    )


class M12ChapterSpecOutput(EngineOutputContract):
    """M12 章节规格引擎输出契约。"""

    spec_id: str = Field(..., description="规格 ID")
    chapter_number: int = Field(..., ge=1, description="章节号")
    title: str = Field(..., min_length=1, max_length=200, description="章节标题")

    target_word_count: int = Field(..., ge=100, description="目标字数")
    volume_number: int | None = Field(None, ge=1, description="所属卷号")

    # 情节要求
    plot_requirements: list[ChapterPlotRequirement] = Field(
        default_factory=list, description="情节点要求"
    )
    scene_settings: list[str] = Field(default_factory=list, description="场景设定")
    mood_tone: str | None = Field(None, description="情绪基调")

    # 角色要求
    required_characters: list[ChapterCharacterRequirement] = Field(
        default_factory=list, description="所需角色"
    )

    # 约束条件
    content_restrictions: list[str] = Field(default_factory=list, description="内容约束")
    style_requirements: list[str] = Field(default_factory=list, description="风格要求")

    # 上下文
    previous_summary: str | None = Field(None, max_length=2000, description="上节概要")
    foreshadowing_to_plant: list[str] = Field(default_factory=list, description="需埋设伏笔")
    foreshadowing_to_resolve: list[str] = Field(default_factory=list, description="需回收伏笔")

    # 特殊要求
    conflict_level: Literal["low", "medium", "high", "climactic"] | None = Field(
        None, description="冲突级别"
    )
    pacing: Literal["slow", "moderate", "fast", "variable"] | None = Field(
        None, description="节奏"
    )


# =============================================================================
# M13: 章节生成引擎输出契约
# =============================================================================

class M13ChapterGenerationOutput(EngineOutputContract):
    """M13 章节生成引擎输出契约。"""

    generation_id: str = Field(..., description="生成 ID")
    chapter_number: int = Field(..., ge=1, description="章节号")
    title: str = Field(..., min_length=1, max_length=200, description="章节标题")

    content: str = Field(..., min_length=100, description="章节正文内容")
    outline: list[str] = Field(default_factory=list, description="章节大纲")

    word_count: int = Field(..., ge=0, description="字数统计")

    generation_metadata: dict[str, Any] | None = Field(None, description="生成元数据")

    used_foreshadowing: list[str] = Field(default_factory=list, description="使用的伏笔")
    planted_foreshadowing: list[str] = Field(default_factory=list, description="新埋设的伏笔")


# =============================================================================
# M14: 质量审核引擎输出契约
# =============================================================================

class QualityDimensionScores(EngineOutputContract):
    """质量维度评分。"""

    coherence: float = Field(..., ge=0, le=100, description="连贯性得分")
    character_consistency: float = Field(..., ge=0, le=100, description="人物一致性得分")
    plot_continuity: float = Field(..., ge=0, le=100, description="情节连续性得分")
    writing_quality: float = Field(..., ge=0, le=100, description="写作质量得分")
    pacing: float = Field(..., ge=0, le=100, description="节奏控制得分")


class QualityIssue(EngineOutputContract):
    """质量问题项。"""

    issue_type: str = Field(..., description="问题类型")
    severity: Literal["critical", "high", "medium", "low", "info"] = Field(
        ..., description="严重程度"
    )
    description: str = Field(..., description="问题描述")
    location: str | None = Field(None, description="问题位置")
    suggestion: str | None = Field(None, description="改进建议")


class ViolatedRule(EngineOutputContract):
    """违反的规则项。"""

    rule_id: str = Field(..., description="规则 ID")
    rule_name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    severity: Literal["critical", "high", "medium", "low"] = Field(..., description="严重程度")


class M14QualityReviewOutput(EngineOutputContract):
    """M14 质量审核引擎输出契约。"""

    review_id: str = Field(..., description="审核 ID")
    chapter_number: int = Field(..., ge=1, description="章节号")

    overall_score: float = Field(..., ge=0, le=100, description="综合评分")
    dimension_scores: QualityDimensionScores = Field(..., description="各维度评分")

    issues: list[QualityIssue] = Field(default_factory=list, description="问题列表")
    violated_rules: list[ViolatedRule] = Field(default_factory=list, description="违反的规则")

    suggestions: list[str] = Field(default_factory=list, description="改进建议")

    is_passed: bool = Field(..., description="是否通过质量检查")
    needs_rewrite: bool = Field(default=False, description="是否需要重写")

    rewrite_decision: dict[str, Any] | None = Field(None, description="重写决策")


# =============================================================================
# 引擎输出验证工具
# =============================================================================

class EngineOutputValidator:
    """引擎输出验证器。"""

    @staticmethod
    def validate_m01_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M01 输出。"""
        try:
            M01ProjectPositioningOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m02_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M02 输出。"""
        try:
            M02StoryThemeOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m03_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M03 输出。"""
        try:
            M03WorldViewOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m04_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M04 输出。"""
        try:
            M04CultivationSystemOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m05_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M05 输出。"""
        try:
            M05GoldenFingerOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m06_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M06 输出。"""
        try:
            M06ArtifactsOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m07_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M07 输出。"""
        try:
            M07FactionsOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m08_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M08 输出。"""
        try:
            M08TimelineOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m09_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M09 输出。"""
        try:
            M09VolumeStructureOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m10_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M10 输出。"""
        try:
            M10CharacterStateOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m11_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M11 输出。"""
        try:
            M11ForeshadowingSystemOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m12_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M12 输出。"""
        try:
            M12ChapterSpecOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m13_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M13 输出。"""
        try:
            M13ChapterGenerationOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])

    @staticmethod
    def validate_m14_output(data: dict[str, Any]) -> ValidationResult:
        """验证 M14 输出。"""
        try:
            M14QualityReviewOutput(**data)
            return ValidationResult(is_valid=True)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[str(e)])


# =============================================================================
# 引擎 ID 到验证器的映射
# =============================================================================

ENGINE_VALIDATORS: dict[str, callable] = {
    "engine.project-position": EngineOutputValidator.validate_m01_output,
    "engine.story-theme": EngineOutputValidator.validate_m02_output,
    "engine.world-rules": EngineOutputValidator.validate_m03_output,
    "engine.cultivation-system": EngineOutputValidator.validate_m04_output,
    "engine.golden-finger": EngineOutputValidator.validate_m05_output,
    "engine.artifacts": EngineOutputValidator.validate_m06_output,
    "engine.faction": EngineOutputValidator.validate_m07_output,
    "engine.timeline": EngineOutputValidator.validate_m08_output,
    "engine.volume-structure": EngineOutputValidator.validate_m09_output,
    "engine.character-state": EngineOutputValidator.validate_m10_output,
    "engine.foreshadowing": EngineOutputValidator.validate_m11_output,
    "engine.chapter-spec": EngineOutputValidator.validate_m12_output,
    "engine.chapter-generation": EngineOutputValidator.validate_m13_output,
    "engine.quality-review": EngineOutputValidator.validate_m14_output,
}


def validate_engine_output(engine_id: str, output: dict[str, Any]) -> ValidationResult:
    """
    验证引擎输出。

    Args:
        engine_id: 引擎 ID
        output: 输出数据

    Returns:
        验证结果
    """
    validator = ENGINE_VALIDATORS.get(engine_id)
    if not validator:
        return ValidationResult(
            is_valid=False,
            errors=[f"未知的引擎 ID: {engine_id}"]
        )

    return validator(output)
