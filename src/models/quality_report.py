"""质量评审统一模型 - M14 引擎相关。

此文件整合了原来的 quality.py 和 quality_report.py，
提供统一的质量报告、规则、章节版本和读者反馈模型。
"""

from enum import Enum
from sqlalchemy import ForeignKey, Integer, String, JSON, Text, Float, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from src.models.base import Base, TimestampMixin


class IssueType(str, Enum):
    """问题类型枚举。"""

    CHARACTER_INCONSISTENCY = "character_inconsistency"
    PLOT_HOLE = "plot_hole"
    DIALOGUE_ISSUE = "dialogue_issue"
    PACING_PROBLEM = "pacing_problem"
    WRITING_QUALITY = "writing_quality"
    COHERENCE_ISSUE = "coherence_issue"
    FACTUAL_ERROR = "factual_error"
    LOGICAL_INCONSISTENCY = "logical_inconsistency"


class IssueSeverity(str, Enum):
    """问题严重程度枚举。"""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class QualityIssue:
    """
    质量问题数据类。

    用于在质量检查过程中收集和传递问题信息。
    """

    def __init__(
        self,
        issue_type: str | IssueType,
        severity: str | IssueSeverity,
        description: str,
        location: str | None = None,
        suggestion: str | None = None,
        metadata: dict | None = None,
    ):
        """
        初始化质量问题。

        Args:
            issue_type: 问题类型
            severity: 严重程度
            description: 问题描述
            location: 位置信息
            suggestion: 修改建议
            metadata: 额外元数据
        """
        self.type = issue_type if isinstance(issue_type, str) else issue_type.value
        self.severity = severity if isinstance(severity, str) else severity.value
        self.description = description
        self.location = location
        self.suggestion = suggestion
        self.metadata = metadata or {}

    def to_dict(self) -> dict:
        """转换为字典格式。"""
        return {
            "type": self.type,
            "severity": self.severity,
            "description": self.description,
            "location": self.location,
            "suggestion": self.suggestion,
            **self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "QualityIssue":
        """从字典创建质量问题。"""
        exclude_keys = {"type", "severity", "description", "location", "suggestion"}
        metadata = {k: v for k, v in data.items() if k not in exclude_keys}
        return cls(
            issue_type=data.get("type", "unknown"),
            severity=data.get("severity", "info"),
            description=data.get("description", ""),
            location=data.get("location"),
            suggestion=data.get("suggestion"),
            metadata=metadata,
        )


class QualityReport(Base, TimestampMixin):
    """
    质量报告模型 - M14 引擎输出。

    每次章节评审都生成一份质量报告。此模型整合了：
    - 原有 quality.py 的简化字段
    - 原有 quality_report.py 的详细字段
    - 新增的人工审批流程字段
    """

    __tablename__ = "quality_reports"

    # 基础字段
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )
    chapter_id: Mapped[str] = mapped_column(
        ForeignKey("chapters.id"), nullable=False, index=True
    )
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # 评分字段（整合自两个模型）
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)  # 综合评分 (0-100)
    dimension_scores: Mapped[dict] = mapped_column(JSON, nullable=False)  # 各维度评分
    # 示例: {
    #   "coherence": 85,
    #   "character_consistency": 90,
    #   "plot_continuity": 80,
    #   "writing_quality": 88,
    #   "pacing": 75
    # }

    # 质量检查结果（整合字段）
    consistency_check: Mapped[dict | None] = mapped_column(JSON)  # 一致性检查结果
    issues: Mapped[list[dict] | None] = mapped_column(JSON)  # 发现的问题
    # 示例: [
    #   {
    #     "type": "character_inconsistency",
    #     "severity": "medium",
    #     "description": "主角性格前后不符",
    #     "location": "第3段",
    #     "suggestion": "建议修改为..."
    #   }
    # ]
    violated_rules: Mapped[list[dict] | None] = mapped_column(JSON)  # 违反的规则
    suggestions: Mapped[list[str] | None] = mapped_column(JSON)  # 改进建议

    # 审核决策字段
    is_passed: Mapped[bool] = mapped_column(Boolean, nullable=False)  # 是否通过质量检查
    needs_rewrite: Mapped[bool] = mapped_column(Boolean, default=False)  # 需要重写
    decision: Mapped[str | None] = mapped_column(String(20))  # 审核决策 (approved/rejected/pending)
    rewrite_count: Mapped[int | None] = mapped_column(Integer)  # 当前重写次数

    # 引擎执行信息
    trace_id: Mapped[str | None] = mapped_column(String(64))  # 审核引擎 trace_id
    model: Mapped[str | None] = mapped_column(String(100))  # 使用的模型
    duration_ms: Mapped[int | None] = mapped_column(Integer)  # 执行时长（毫秒）

    # 版本控制
    version: Mapped[int] = mapped_column(Integer, default=1)  # 版本号（章节可能多次审核）

    # 人工审批流程字段
    approval_status: Mapped[str | None] = mapped_column(String(20))  # 审批状态 (approved/rejected/pending)
    approved_by: Mapped[str | None] = mapped_column(String(64))  # 批准人 ID
    approved_at: Mapped[datetime | None] = mapped_column(DateTime)  # 批准时间
    approval_notes: Mapped[str | None] = mapped_column(Text)  # 批准备注
    rejected_by: Mapped[str | None] = mapped_column(String(64))  # 拒绝人 ID
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime)  # 拒绝时间
    rejection_reason: Mapped[str | None] = mapped_column(Text)  # 拒绝原因


class QualityRule(Base, TimestampMixin):
    """
    质量规则模型 - 定义质量检查规则。

    可以是项目自定义或全局规则。
    """

    __tablename__ = "quality_rules"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id"), nullable=True, index=True
    )  # NULL 表示全局规则

    # 规则标识
    rule_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    # 规则名称
    name: Mapped[str] = mapped_column(String(200), nullable=False)

    # 规则分类
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    # coherence/character/plot/writing_style/pacing/dialogue

    # 规则描述
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # 检查类型
    check_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # manual/automated/llm_based

    # 严重程度
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    # critical/high/medium/low/info

    # 规则配置 (JSON)
    config: Mapped[dict | None] = mapped_column(JSON)
    # 示例: {
    #   "min_score": 80,
    #   "keywords": ["突然", "幸好", "巧合"],
    #   "patterns": ["..."]
    # }

    # 是否启用
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # 权重（用于综合评分）
    weight: Mapped[float] = mapped_column(Float, default=1.0)


class ChapterVersion(Base, TimestampMixin):
    """
    章节版本模型 - 支持章节的版本管理。

    每次 M13 生成或 M14 重写后创建新版本。
    """

    __tablename__ = "chapter_versions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )
    chapter_id: Mapped[str] = mapped_column(
        ForeignKey("chapters.id"), nullable=False, index=True
    )

    # 版本号
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # 章节内容
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # 字数
    word_count: Mapped[int] = mapped_column(Integer, nullable=False)

    # 生成方式
    generation_method: Mapped[str] = mapped_column(String(50), nullable=False)
    # ai_generated/ai_revised/manual_edited

    # 引擎 trace_id
    trace_id: Mapped[str | None] = mapped_column(String(64))

    # 质量报告 ID（关联到 QualityReport）
    quality_report_id: Mapped[str | None] = mapped_column(
        ForeignKey("quality_reports.id")
    )

    # 变更说明
    change_notes: Mapped[str | None] = mapped_column(Text)

    # 是否为当前版本
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        # 确保同一章节只有一个当前版本
        # 注意：部分唯一索引需要在迁移脚本中创建
        # CREATE UNIQUE INDEX chapter_current_version ON chapter_versions (chapter_id)
        # WHERE is_current = true;
    )


class ReaderFeedback(Base, TimestampMixin):
    """
    读者反馈模型 - 收集读者对章节的反馈。

    用于质量持续改进。
    """

    __tablename__ = "reader_feedback"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )
    chapter_id: Mapped[str] = mapped_column(
        ForeignKey("chapters.id"), nullable=False, index=True
    )

    # 反馈来源
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    # internal_tester/beta_reader/formal_reader

    # 评分 (1-5)
    rating: Mapped[int | None] = mapped_column(Integer)

    # 反馈内容
    feedback_text: Mapped[str | None] = mapped_column(Text)

    # 情感标签
    sentiment: Mapped[str | None] = mapped_column(String(20))
    # positive/neutral/negative

    # 标签 (JSON)
    tags: Mapped[list[str] | None] = mapped_column(JSON)
    # ["精彩", "节奏慢", "人物生动"]

    # 是否已处理
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
