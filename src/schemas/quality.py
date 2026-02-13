"""质量评审 Pydantic 模型。"""

from pydantic import BaseModel, Field
from typing import Any

from src.schemas.base import BaseSchema, BaseResponse


class QualityDimensionScore(BaseSchema):
    """质量维度评分。"""

    coherence: float = Field(description="连贯性得分", ge=0, le=100)
    character_consistency: float = Field(description="人物一致性得分", ge=0, le=100)
    plot_continuity: float = Field(description="情节连续性得分", ge=0, le=100)
    writing_quality: float = Field(description="写作质量得分", ge=0, le=100)
    pacing: float = Field(description="节奏控制得分", ge=0, le=100)


class QualityIssue(BaseSchema):
    """质量问题。"""

    type: str = Field(description="问题类型")
    severity: str = Field(description="严重程度: critical/high/medium/low")
    description: str = Field(description="问题描述")
    location: str | None = Field(None, description="问题位置")
    suggestion: str | None = Field(None, description="改进建议")


class QualityRule(BaseSchema):
    """质量规则。"""

    rule_id: str = Field(description="规则ID")
    rule_name: str = Field(description="规则名称")
    description: str = Field(description="规则描述")


class QualityReportCreate(BaseSchema):
    """创建质量报告请求。"""

    chapter_number: int = Field(description="章节号", ge=1)
    overall_score: float = Field(description="综合评分", ge=0, le=100)
    dimension_scores: dict[str, float] = Field(description="各维度评分")
    issues: list[QualityIssue] = Field(default_factory=list, description="问题列表")
    violated_rules: list[QualityRule] = Field(default_factory=list, description="违反的规则")
    suggestions: list[str] = Field(default_factory=list, description="改进建议")
    is_passed: bool = Field(description="是否通过")
    needs_rewrite: bool = Field(default=False, description="是否需要重写")


class QualityReportDetail(BaseResponse):
    """质量报告详情。"""

    id: str
    project_id: str
    chapter_id: str
    chapter_number: int
    overall_score: float
    dimension_scores: dict[str, Any]
    issues: list[dict[str, Any]] | None
    violated_rules: list[dict[str, Any]] | None
    suggestions: list[str] | None
    is_passed: bool
    needs_rewrite: bool
    version: int
    created_at: str | None = None


class QualityRuleCreate(BaseSchema):
    """创建质量规则请求。"""

    rule_id: str = Field(description="规则标识")
    name: str = Field(description="规则名称")
    category: str = Field(description="规则分类")
    description: str = Field(description="规则描述")
    check_type: str = Field(description="检查类型")
    severity: str = Field(description="严重程度")
    config: dict | None = Field(None, description="规则配置")
    weight: float = Field(default=1.0, description="权重", ge=0, le=10)


class QualityRuleDetail(BaseResponse):
    """质量规则详情。"""

    id: str
    project_id: str | None
    rule_id: str
    name: str
    category: str
    description: str
    check_type: str
    severity: str
    config: dict | None
    is_enabled: bool
    weight: float
    created_at: str | None = None


class ChapterVersionCreate(BaseSchema):
    """创建章节版本请求。"""

    chapter_id: str = Field(description="章节ID")
    version_number: int = Field(description="版本号", ge=1)
    content: str = Field(description="章节内容")
    generation_method: str = Field(description="生成方式")
    change_notes: str | None = Field(None, description="变更说明")


class ChapterVersionDetail(BaseResponse):
    """章节版本详情。"""

    id: str
    project_id: str
    chapter_id: str
    version_number: int
    word_count: int
    generation_method: str
    quality_report_id: str | None
    change_notes: str | None
    is_current: bool
    created_at: str | None = None


class ReaderFeedbackCreate(BaseSchema):
    """创建读者反馈请求。"""

    chapter_id: str = Field(description="章节ID")
    source: str = Field(description="反馈来源")
    rating: int | None = Field(None, ge=1, le=5, description="评分 1-5")
    feedback_text: str | None = Field(None, description="反馈内容")
    sentiment: str | None = Field(None, description="情感倾向")
    tags: list[str] = Field(default_factory=list, description="标签")


class ReaderFeedbackDetail(BaseResponse):
    """读者反馈详情。"""

    id: str
    project_id: str
    chapter_id: str
    source: str
    rating: int | None
    feedback_text: str | None
    sentiment: str | None
    tags: list[str] | None
    is_processed: bool
    created_at: str | None = None


class QualityMetricsResponse(BaseSchema):
    """质量指标响应。"""

    project_id: str
    total_chapters: int
    reviewed_chapters: int
    average_score: float
    passed_rate: float
    common_issues: list[dict[str, Any]]
    improvement_trends: list[dict[str, Any]] | None


# ========== 别名类（用于向后兼容和测试） ==========

class QualityReviewCreate(QualityReportCreate):
    """质量评审创建请求别名（向后兼容）。"""
    pass


class QualityReportResponse(QualityReportDetail):
    """质量报告响应别名（向后兼容）。"""
    pass
