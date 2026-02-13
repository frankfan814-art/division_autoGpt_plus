"""M08-M14 引擎输出 Schema - 用于验证和类型安全。"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ============ M08 时间轴引擎输出 ============

class TimelineEventItem(BaseModel):
    """单个时间线事件。"""

    chapter: int = Field(..., description="所在章节号")
    title: str = Field(..., min_length=1, max_length=200, description="事件标题")
    summary: str = Field(..., min_length=1, max_length=1000, description="事件概要")
    impact_level: str = Field(
        ...,
        pattern=r"^(critical|major|minor|background)$",
        description="影响级别"
    )
    participants: list[str] = Field(default_factory=list, description="参与角色")
    locations: list[str] = Field(default_factory=list, description="涉及地点")
    related_foreshadowing: list[str] = Field(default_factory=list, description="关联伏笔")


class TimelineOutput(BaseModel):
    """M08 时间轴引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    timeline_id: str = Field(..., description="时间线 ID", alias="timelineId")
    total_chapters: int = Field(..., ge=1, description="总章节数", alias="totalChapters")
    events: list[TimelineEventItem] = Field(..., min_length=1, description="事件列表")
    main_plot_points: list[str] = Field(default_factory=list, description="主线剧情点", alias="mainPlotPoints")
    subplot_points: list[str] = Field(default_factory=list, description="支线剧情点", alias="subplotPoints")

    @field_validator("events")
    @classmethod
    def validate_events_chapter_order(cls, v: list[TimelineEventItem]) -> list[TimelineEventItem]:
        """验证事件按章节顺序排列。"""
        chapters = [e.chapter for e in v]
        if chapters != sorted(chapters):
            raise ValueError("事件必须按章节号顺序排列")
        return v


# ============ M09 分卷结构引擎输出 ============

class VolumeOutput(BaseModel):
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


class VolumeStructureOutput(BaseModel):
    """M09 分卷结构引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    structure_id: str = Field(..., description="结构 ID", alias="structureId")
    volumes: list[VolumeOutput] = Field(..., min_length=1, description="卷册列表")
    total_volumes: int = Field(..., ge=1, description="总卷数", alias="totalVolumes")
    total_estimated_words: int = Field(..., ge=0, description="总预估字数", alias="totalEstimatedWords")
    structure_notes: str | None = Field(None, max_length=2000, description="结构说明", alias="structureNotes")

    @field_validator("volumes")
    @classmethod
    def validate_volume_sequence(cls, v: list[VolumeOutput]) -> list[VolumeOutput]:
        """验证卷册连续性。"""
        for i in range(len(v) - 1):
            if v[i].end_chapter + 1 != v[i + 1].start_chapter:
                raise ValueError(f"卷册 {i + 1} 和 {i + 2} 之间章节不连续")
        return v


# ============ M10 人物状态机引擎输出 ============

class CharacterAttribute(BaseModel):
    """角色属性。"""

    cultivation_level: str | None = Field(None, description="修炼等级")
    health: int | None = Field(None, ge=0, le=100, description="健康值")
    mood: str | None = Field(None, description="情绪状态")
    wealth_level: str | None = Field(None, description="财富等级")
    social_status: str | None = Field(None, description="社会地位")


class CharacterRelationship(BaseModel):
    """角色关系。"""

    target_character: str = Field(..., description="目标角色")
    relationship_type: str = Field(..., description="关系类型")
    intensity: int = Field(..., ge=0, le=10, description="关系强度")
    description: str | None = Field(None, description="关系描述")


class CharacterStateOutput(BaseModel):
    """M10 人物状态机引擎输出。"""

    character_id: str = Field(..., description="角色 ID")
    character_name: str = Field(..., min_length=1, max_length=100, description="角色名称")
    current_chapter: int = Field(..., ge=1, description="当前章节")
    attributes: CharacterAttribute = Field(..., description="角色属性")
    relationships: list[CharacterRelationship] = Field(default_factory=list, description="角色关系")
    active_goals: list[str] = Field(default_factory=list, description="当前目标")
    internal_conflicts: list[str] = Field(default_factory=list, description="内心冲突")
    character_arc_position: str | None = Field(None, description="角色弧光位置")


class CharacterStatesOutput(BaseModel):
    """M10 人物状态机引擎完整输出。"""

    model_config = ConfigDict(populate_by_name=True)

    state_set_id: str = Field(..., description="状态集 ID", alias="stateSetId")
    reference_chapter: int = Field(..., ge=1, description="参考章节", alias="referenceChapter")
    characters: list[CharacterStateOutput] = Field(..., min_length=1, description="角色状态列表")
    global_notes: str | None = Field(None, max_length=2000, description="全局说明", alias="globalNotes")


# ============ M11 伏笔系统引擎输出 ============

class ForeshadowingItem(BaseModel):
    """单个伏笔。"""

    foreshadowing_id: str = Field(..., description="伏笔 ID")
    title: str = Field(..., min_length=1, max_length=200, description="伏笔标题")
    description: str = Field(..., min_length=1, max_length=1000, description="伏笔描述")
    plant_chapter: int = Field(..., ge=1, description="埋设章节")
    resolution_chapter: int | None = Field(None, ge=1, description="回收章节")
    status: str = Field(
        ...,
        pattern=r"^(planted|developing|resolved|abandoned)$",
        description="伏笔状态"
    )
    importance_level: str = Field(
        ...,
        pattern=r"^(critical|major|minor)$",
        description="重要级别"
    )
    related_characters: list[str] = Field(default_factory=list, description="相关角色")
    related_factions: list[str] = Field(default_factory=list, description="相关势力")
    hints: list[str] = Field(default_factory=list, description="伏笔线索")


class ForeshadowingSystemOutput(BaseModel):
    """M11 伏笔系统引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    system_id: str = Field(..., description="系统 ID", alias="systemId")
    foreshadowings: list[ForeshadowingItem] = Field(..., min_length=0, description="伏笔列表")
    total_count: int = Field(..., ge=0, description="总数量", alias="totalCount")
    critical_count: int = Field(..., ge=0, description="关键伏笔数量", alias="criticalCount")
    resolution_plan: str | None = Field(None, max_length=2000, description="回收计划", alias="resolutionPlan")


# ============ M12 章节规格引擎输出 ============

class ChapterCharacterRequirement(BaseModel):
    """章节角色要求。"""

    character_id: str = Field(..., description="角色 ID")
    role: str = Field(..., description="角色定位")
    appearance_note: str | None = Field(None, description="出场说明")
    state_changes: dict[str, Any] = Field(default_factory=dict, description="状态变化")


class ChapterPlotRequirement(BaseModel):
    """章节情节点要求。"""

    plot_point_id: str = Field(..., description="情节点 ID")
    description: str = Field(..., description="情节点描述")
    priority: str = Field(
        ...,
        pattern=r"^(mandatory|important|optional)$",
        description="优先级"
    )
    target_chapter_position: str = Field(
        ...,
        pattern=r"^(opening|middle|climax|ending)$",
        description="目标章节位置"
    )


class ChapterSpecOutput(BaseModel):
    """M12 章节规格引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    spec_id: str = Field(..., description="规格 ID")
    chapter_number: int = Field(..., ge=1, description="章节号", alias="chapterNumber")
    title: str = Field(..., min_length=1, max_length=200, description="章节标题")
    target_word_count: int = Field(..., ge=100, description="目标字数")
    volume_number: int | None = Field(None, ge=1, description="所属卷号")

    # 情节要求
    plot_requirements: list[ChapterPlotRequirement] = Field(
        default_factory=list,
        description="情节点要求"
    )
    scene_settings: list[str] = Field(default_factory=list, description="场景设定")
    mood_tone: str | None = Field(None, description="情绪基调")

    # 角色要求
    required_characters: list[ChapterCharacterRequirement] = Field(
        default_factory=list,
        description="所需角色"
    )

    # 约束条件
    content_restrictions: list[str] = Field(default_factory=list, description="内容约束")
    style_requirements: list[str] = Field(default_factory=list, description="风格要求")

    # 上下文
    previous_summary: str | None = Field(None, max_length=2000, description="上节概要")
    foreshadowing_to_plant: list[str] = Field(default_factory=list, description="需埋设伏笔")
    foreshadowing_to_resolve: list[str] = Field(default_factory=list, description="需回收伏笔")

    # 特殊要求
    conflict_level: str | None = Field(
        None,
        pattern=r"^(low|medium|high|climactic)$",
        description="冲突级别"
    )
    pacing: str | None = Field(
        None,
        pattern=r"^(slow|moderate|fast|variable)$",
        description="节奏"
    )


# ============ M13 章节生成引擎输出 ============

class ChapterGenerationOutput(BaseModel):
    """M13 章节生成引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    generation_id: str = Field(..., description="生成 ID")
    chapter_number: int = Field(..., ge=1, description="章节号", alias="chapterNumber")
    title: str = Field(..., min_length=1, max_length=200, description="章节标题")
    content: str = Field(..., min_length=100, description="章节正文内容")
    outline: list[str] = Field(default_factory=list, description="章节大纲")
    word_count: int = Field(..., ge=0, description="字数统计", alias="wordCount")
    generation_metadata: dict[str, Any] | None = Field(None, description="生成元数据")
    used_foreshadowing: list[str] = Field(default_factory=list, description="使用的伏笔")
    planted_foreshadowing: list[str] = Field(default_factory=list, description="新埋设的伏笔")


# ============ M14 质量审核引擎输出 ============

class QualityDimensionScores(BaseModel):
    """质量维度评分。"""

    coherence: float = Field(..., ge=0, le=100, description="连贯性得分")
    character_consistency: float = Field(..., ge=0, le=100, description="人物一致性得分")
    plot_continuity: float = Field(..., ge=0, le=100, description="情节连续性得分")
    writing_quality: float = Field(..., ge=0, le=100, description="写作质量得分")
    pacing: float = Field(..., ge=0, le=100, description="节奏控制得分")


class QualityIssueItem(BaseModel):
    """质量问题项。"""

    type: str = Field(..., description="问题类型")
    severity: str = Field(
        ...,
        pattern=r"^(critical|high|medium|low|info)$",
        description="严重程度"
    )
    description: str = Field(..., description="问题描述")
    location: str | None = Field(None, description="问题位置")
    suggestion: str | None = Field(None, description="改进建议")


class ViolatedRuleItem(BaseModel):
    """违反的规则项。"""

    rule_id: str = Field(..., description="规则 ID")
    rule_name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    severity: str = Field(..., description="严重程度")


class QualityReviewOutput(BaseModel):
    """M14 质量审核引擎输出。"""

    model_config = ConfigDict(populate_by_name=True)

    review_id: str = Field(..., description="审核 ID")
    chapter_number: int = Field(..., ge=1, description="章节号", alias="chapterNumber")
    overall_score: float = Field(..., ge=0, le=100, description="综合评分")
    dimension_scores: QualityDimensionScores = Field(..., description="各维度评分")
    issues: list[QualityIssueItem] = Field(default_factory=list, description="问题列表")
    violated_rules: list[ViolatedRuleItem] = Field(default_factory=list, description="违反的规则")
    suggestions: list[str] = Field(default_factory=list, description="改进建议")
    is_passed: bool = Field(..., description="是否通过质量检查")
    needs_rewrite: bool = Field(default=False, description="是否需要重写")
    rewrite_decision: dict[str, Any] | None = Field(None, description="重写决策")


# ============ 引擎执行状态（写入 project.engine_status） ============

class EngineExecutionStatus(BaseModel):
    """引擎执行状态（用于 project.engine_status）。"""

    engine_id: str = Field(..., description="引擎 ID")
    status: str = Field(
        ...,
        pattern=r"^(pending|running|completed|failed|skipped)$",
        description="执行状态"
    )
    last_executed_at: datetime | None = Field(None, description="最后执行时间")
    trace_id: str | None = Field(None, description="关联 Trace ID")
    output_summary: dict[str, Any] | None = Field(None, description="输出摘要")
    error_message: str | None = Field(None, description="错误信息")
    retry_count: int = Field(default=0, ge=0, description="重试次数")
    execution_time_ms: int | None = Field(None, ge=0, description="执行时间（毫秒）")


# ============ 引擎输出验证结果 ============

class EngineOutputValidationResult(BaseModel):
    """引擎输出验证结果。"""

    is_valid: bool = Field(..., description="是否有效")
    errors: list[str] = Field(default_factory=list, description="错误列表")
    warnings: list[str] = Field(default_factory=list, description="警告列表")
    validated_data: dict[str, Any] | None = Field(None, description="验证后的数据")
