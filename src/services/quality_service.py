"""质量评审服务 - M13-M14 生成审核核心服务。

包含：
- 评分规则管理
- 冲突检测规则
- 重写策略
- 版本管理
- 质量报告导出

事务策略（多次 commit 模式）：
- 所有服务方法均在内部执行 commit（create_version、init_default_rules、create_feedback 等）
- 与 StateWritebackService 保持一致的事务策略
- 设计权衡：
  * 优点：简化调用方代码，适合 Web API 场景，错误处理清晰
  * 缺点：事务数量较多，无法保证跨步骤的原子性
"""

import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.models.quality_report import QualityReport, QualityRule, ChapterVersion, ReaderFeedback
from src.models.chapter import Chapter
from src.core.exceptions import ErrorCode, AppException

logger = logging.getLogger(__name__)


# ============ 预定义的质量规则 ============

DEFAULT_QUALITY_RULES = [
    {
        "rule_id": "coherence_min_score",
        "name": "连贯性最低分",
        "category": "coherence",
        "description": "章节内容必须保持逻辑连贯，前后呼应",
        "check_type": "automated",
        "severity": "high",
        "config": {"min_score": 70},
        "weight": 2.0,
    },
    {
        "rule_id": "character_consistency",
        "name": "人物一致性检查",
        "category": "character",
        "description": "人物性格、能力、行为必须与之前设定一致",
        "check_type": "llm_based",
        "severity": "critical",
        "config": {
            "check_attributes": ["personality", "abilities", "relationships"],
            "tolerance": "low",
        },
        "weight": 3.0,
    },
    {
        "rule_id": "plot_continuity",
        "name": "情节连续性检查",
        "category": "plot",
        "description": "情节发展必须符合时间线和伏笔设定",
        "check_type": "llm_based",
        "severity": "high",
        "config": {
            "check_timeline": True,
            "check_foreshadowing": True,
        },
        "weight": 2.5,
    },
    {
        "rule_id": "no_deus_ex_machina",
        "name": "禁止机械降神",
        "category": "plot",
        "description": "不能突然出现未铺垫的解决方案",
        "check_type": "llm_based",
        "severity": "critical",
        "config": {
            "keywords": ["突然", "幸好", "巧合", "奇迹般"],
            "require_setup": True,
        },
        "weight": 5.0,
    },
    {
        "rule_id": "dialogue_quality",
        "name": "对话质量检查",
        "category": "writing_style",
        "description": "对话应符合人物性格，推动情节发展",
        "check_type": "llm_based",
        "severity": "medium",
        "config": {
            "min_dialogue_ratio": 0.1,
            "check_character_voice": True,
        },
        "weight": 1.5,
    },
    {
        "rule_id": "pacing_control",
        "name": "节奏控制检查",
        "category": "pacing",
        "description": "章节节奏应合理，有张有弛",
        "check_type": "automated",
        "severity": "medium",
        "config": {
            "target_paragraphs": 20,
            "variance_tolerance": 0.3,
        },
        "weight": 1.0,
    },
    {
        "rule_id": "word_count_range",
        "name": "字数范围检查",
        "category": "pacing",
        "description": "章节字数应在目标范围内",
        "check_type": "automated",
        "severity": "medium",
        "config": {
            "min_ratio": 0.8,
            "max_ratio": 1.2,
        },
        "weight": 1.0,
    },
    {
        "rule_id": "writing_quality",
        "name": "写作质量检查",
        "category": "writing_style",
        "description": "文笔流畅，描写生动，无明显语病",
        "check_type": "llm_based",
        "severity": "medium",
        "config": {
            "check_grammar": True,
            "check_vividness": True,
        },
        "weight": 2.0,
    },
]


class QualityRuleService:
    """质量规则管理服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def init_default_rules(self, project_id: str | None = None) -> list[QualityRule]:
        """
        初始化默认质量规则。

        Args:
            project_id: 项目 ID，如果为 None 则创建全局规则

        Returns:
            创建的规则列表
        """
        created_rules = []

        for rule_config in DEFAULT_QUALITY_RULES:
            # 检查规则是否已存在
            result = await self.db.execute(
                select(QualityRule).where(
                    QualityRule.rule_id == rule_config["rule_id"],
                    QualityRule.project_id == project_id,
                )
            )
            existing = await result.scalar_one_or_none()

            if not existing:
                rule = QualityRule(
                    id=str(uuid.uuid4()),
                    project_id=project_id,
                    rule_id=rule_config["rule_id"],
                    name=rule_config["name"],
                    category=rule_config["category"],
                    description=rule_config["description"],
                    check_type=rule_config["check_type"],
                    severity=rule_config["severity"],
                    config=rule_config.get("config"),
                    is_enabled=True,
                    weight=rule_config["weight"],
                )
                self.db.add(rule)
                created_rules.append(rule)

        await self.db.commit()
        logger.info(f"初始化默认质量规则: {len(created_rules)} 条")
        return created_rules

    async def get_active_rules(
        self,
        project_id: str | None = None,
        category: str | None = None,
    ) -> list[QualityRule]:
        """
        获取激活的质量规则。

        Args:
            project_id: 项目 ID
            category: 规则分类（可选）

        Returns:
            规则列表
        """
        query = select(QualityRule).where(QualityRule.is_enabled == True)

        if project_id:
            query = query.where(
                (QualityRule.project_id == project_id) | (QualityRule.project_id.is_(None))
            )
        else:
            query = query.where(QualityRule.project_id.is_(None))

        if category:
            query = query.where(QualityRule.category == category)

        result = await self.db.execute(query.order_by(QualityRule.weight.desc()))
        scalars_result = await result.scalars()
        return list(await scalars_result.all())


class QualityScoringService:
    """质量评分服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def calculate_score(
        self,
        chapter_id: str,
        content: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """
        计算章节质量评分。

        Args:
            chapter_id: 章节 ID（用于日志记录和追踪）
            content: 章节内容
            context: 上下文信息（包含人物、情节等）

        Returns:
            评分结果
        """
        logger.info(f"开始计算章节质量评分: chapter_id={chapter_id}")

        rule_service = QualityRuleService(self.db)
        rules = await rule_service.get_active_rules()

        # 维度评分 - 使用文档要求的5个维度
        # plot: 情节
        # character: 人物
        # writing: 文笔
        # foreshadowing: 伏笔
        # pacing: 节奏
        dimension_scores = {
            "plot": 0.0,
            "character": 0.0,
            "writing": 0.0,
            "foreshadowing": 0.0,
            "pacing": 0.0,
        }

        # 违反的规则
        violated_rules = []
        issues = []

        # 按类别分组规则
        category_rules = {}
        for rule in rules:
            if rule.category not in category_rules:
                category_rules[rule.category] = []
            category_rules[rule.category].append(rule)

        # 执行规则检查
        total_weight = 0.0
        weighted_sum = 0.0

        for category, category_rule_list in category_rules.items():
            category_score = 100.0
            category_weight = 0.0

            for rule in category_rule_list:
                category_weight += rule.weight
                rule_result = await self._check_rule(rule, content, context)

                if not rule_result["passed"]:
                    category_score -= rule_result["penalty"]
                    violated_rules.append({
                        "rule_id": rule.rule_id,
                        "rule_name": rule.name,
                        "description": rule.description,
                        "severity": rule.severity,
                    })
                    issues.append({
                        "type": rule.category,
                        "severity": rule.severity,
                        "description": rule_result["description"],
                        "suggestion": rule_result.get("suggestion"),
                    })

            # 归类到维度（使用新的映射）
            dimension_key = self._category_to_dimension(category)
            if dimension_key:
                dimension_scores[dimension_key] = max(0, category_score)

            total_weight += category_weight
            weighted_sum += category_score * category_weight

        # 计算综合评分
        overall_score = weighted_sum / total_weight if total_weight > 0 else 0.0

        # 质量阈值：总分≥75 + 各维度最低分 + 冲突率≤1%
        MIN_OVERALL_SCORE = 75.0
        MIN_DIMENSION_SCORE = 60.0
        MAX_CONFLICT_RATE = 0.01  # 1%

        # 检查各维度最低分
        dimension_pass = all(score >= MIN_DIMENSION_SCORE for score in dimension_scores.values())

        # 计算冲突率（简化实现：基于 critical 级别问题数量）
        critical_count = sum(1 for i in issues if i.get("severity") == "critical")
        total_issues = len(issues)
        conflict_rate = critical_count / max(total_issues, 1)

        # 决定是否通过
        is_passed = (
            overall_score >= MIN_OVERALL_SCORE and
            dimension_pass and
            conflict_rate <= MAX_CONFLICT_RATE
        )
        needs_rewrite = (
            overall_score < 60.0 or
            not dimension_pass or
            conflict_rate > MAX_CONFLICT_RATE or
            any(i["severity"] == "critical" for i in issues)
        )

        logger.info(
            f"章节质量评分完成: chapter_id={chapter_id}, "
            f"score={overall_score:.1f}, passed={is_passed}, issues={len(issues)}"
        )

        return {
            "overall_score": round(overall_score, 2),
            "dimension_scores": dimension_scores,
            "violated_rules": violated_rules,
            "issues": issues,
            "is_passed": is_passed,
            "needs_rewrite": needs_rewrite,
            "quality_thresholds": {
                "min_overall_score": MIN_OVERALL_SCORE,
                "min_dimension_score": MIN_DIMENSION_SCORE,
                "max_conflict_rate": MAX_CONFLICT_RATE,
            },
            "conflict_rate": round(conflict_rate, 3),
        }

    async def _check_rule(
        self,
        rule: QualityRule,
        content: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """
        检查单条规则。

        Args:
            rule: 质量规则
            content: 章节内容
            context: 上下文

        Returns:
            检查结果
        """
        config = rule.config or {}

        if rule.check_type == "automated":
            return await self._check_automated_rule(rule, content, config)
        elif rule.check_type == "llm_based":
            return await self._check_llm_rule(rule, content, context, config)
        else:
            return {"passed": True, "penalty": 0}

    async def _check_automated_rule(
        self,
        rule: QualityRule,
        content: str,
        config: dict,
    ) -> dict[str, Any]:
        """自动化规则检查。"""
        if rule.rule_id == "coherence_min_score":
            # 简化的连贯性检查：检查段落长度分布
            paragraphs = content.split("\n\n")
            if len(paragraphs) < 3:
                return {
                    "passed": False,
                    "penalty": 30,
                    "description": "段落数过少，可能缺乏充分展开",
                }
            return {"passed": True, "penalty": 0}

        elif rule.rule_id == "word_count_range":
            word_count = len(content)
            target = config.get("target", 3000)
            min_words = target * config.get("min_ratio", 0.8)
            max_words = target * config.get("max_ratio", 1.2)

            if word_count < min_words:
                return {
                    "passed": False,
                    "penalty": 20,
                    "description": f"字数不足: {word_count} < {min_words}",
                    "suggestion": f"建议增加至少 {min_words - word_count} 字",
                }
            elif word_count > max_words:
                return {
                    "passed": False,
                    "penalty": 10,
                    "description": f"字数过多: {word_count} > {max_words}",
                }
            return {"passed": True, "penalty": 0}

        elif rule.rule_id == "pacing_control":
            paragraphs = content.split("\n\n")
            target = config.get("target_paragraphs", 20)
            variance = config.get("variance_tolerance", 0.3)

            if abs(len(paragraphs) - target) / target > variance:
                return {
                    "passed": False,
                    "penalty": 15,
                    "description": f"段落数偏离目标: {len(paragraphs)} vs {target}",
                }
            return {"passed": True, "penalty": 0}

        return {"passed": True, "penalty": 0}

    async def _check_llm_rule(
        self,
        rule: QualityRule,
        content: str,
        context: dict,
        config: dict,
    ) -> dict[str, Any]:
        """基于 LLM 的规则检查。"""
        # 简化实现：基于关键词的启发式检查
        if rule.rule_id == "no_deus_ex_machina":
            keywords = config.get("keywords", ["突然", "幸好", "巧合"])
            found_keywords = [kw for kw in keywords if kw in content]

            if found_keywords:
                return {
                    "passed": False,
                    "penalty": 40,
                    "description": f"检测到可能的机械降神: {', '.join(found_keywords)}",
                    "suggestion": "需要在前文进行铺垫，避免突兀解决方案",
                }
            return {"passed": True, "penalty": 0}

        elif rule.rule_id == "dialogue_quality":
            # 检查对话比例（检测中英文引号）
            # 英文: " '  |  中文: " " ' '
            quote_chars = ('"', "'", '\u201c', '\u201d', '\u2018', '\u2019')
            dialogue_chars = sum(len(line) for line in content.split("\n") if any(q in line for q in quote_chars))
            ratio = dialogue_chars / len(content) if content else 0

            min_ratio = config.get("min_dialogue_ratio", 0.1)
            if ratio < min_ratio:
                return {
                    "passed": False,
                    "penalty": 15,
                    "description": f"对话比例过低: {ratio:.1%}",
                    "suggestion": "建议增加角色对话，增强互动性",
                }
            return {"passed": True, "penalty": 0}

        # 其他 LLM 规则暂时返回通过
        return {"passed": True, "penalty": 0}

    def _category_to_dimension(self, category: str) -> str | None:
        """
        将规则类别映射到评分维度。

        新的5维度映射：
        - plot: 情节
        - character: 人物
        - writing: 文笔
        - foreshadowing: 伏笔
        - pacing: 节奏
        """
        mapping = {
            # 情节相关
            "plot": "plot",
            "coherence": "plot",  # 连贯性归入情节

            # 人物相关
            "character": "character",

            # 文笔相关
            "writing_style": "writing",
            "dialogue": "writing",  # 对话归入文笔

            # 伏笔相关
            "foreshadowing": "foreshadowing",

            # 节奏相关
            "pacing": "pacing",
        }
        return mapping.get(category)


class ChapterVersionService:
    """章节版本管理服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_version(
        self,
        project_id: str,
        chapter_id: str,
        content: str,
        generation_method: str,
        quality_report_id: str | None = None,
        change_notes: str | None = None,
        trace_id: str | None = None,
    ) -> ChapterVersion:
        """
        创建新章节版本。

        Args:
            project_id: 项目 ID
            chapter_id: 章节 ID
            content: 章节内容
            generation_method: 生成方式
            quality_report_id: 质量报告 ID
            change_notes: 变更说明
            trace_id: 引擎 trace ID

        Returns:
            创建的版本对象
        """
        # 获取当前最大版本号
        result = await self.db.execute(
            select(func.max(ChapterVersion.version_number))
            .where(ChapterVersion.chapter_id == chapter_id)
        )
        max_version = (await result.scalar_one()) or 0
        new_version = max_version + 1

        # 取消之前的当前版本（将 is_current 设为 False）
        from sqlalchemy import update
        await self.db.execute(
            update(ChapterVersion)
            .where(
                ChapterVersion.chapter_id == chapter_id,
                ChapterVersion.is_current == True,
            )
            .values(is_current=False)
        )

        # 创建新版本
        version = ChapterVersion(
            id=str(uuid.uuid4()),
            project_id=project_id,
            chapter_id=chapter_id,
            version_number=new_version,
            content=content,
            word_count=len(content),
            generation_method=generation_method,
            trace_id=trace_id,
            quality_report_id=quality_report_id,
            change_notes=change_notes,
            is_current=True,
        )

        self.db.add(version)

        # 同步章节当前内容与版本号
        chapter_result = await self.db.execute(
            select(Chapter).where(Chapter.id == chapter_id)
        )
        chapter = await chapter_result.scalar_one_or_none()
        if chapter:
            chapter.content = content
            chapter.word_count = len(content)
            chapter.version = new_version
            chapter.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(version)

        logger.info(
            f"创建章节版本: chapter_id={chapter_id}, "
            f"version={new_version}, method={generation_method}"
        )

        return version

    async def get_version_history(
        self,
        chapter_id: str,
        limit: int = 10,
    ) -> list[ChapterVersion]:
        """
        获取章节版本历史。

        Args:
            chapter_id: 章节 ID
            limit: 返回数量限制

        Returns:
            版本列表（按版本号降序）
        """
        result = await self.db.execute(
            select(ChapterVersion)
            .where(ChapterVersion.chapter_id == chapter_id)
            .order_by(ChapterVersion.version_number.desc())
            .limit(limit)
        )
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def revert_to_version(
        self,
        chapter_id: str,
        version_number: int,
    ) -> ChapterVersion:
        """
        回滚到指定版本。

        Args:
            chapter_id: 章节 ID
            version_number: 目标版本号

        Returns:
            恢复后的当前版本
        """
        # 获取目标版本
        result = await self.db.execute(
            select(ChapterVersion).where(
                ChapterVersion.chapter_id == chapter_id,
                ChapterVersion.version_number == version_number,
            )
        )
        target_version = await result.scalar_one_or_none()

        if not target_version:
            raise AppException(
                code=ErrorCode.NOT_FOUND,
                message=f"版本不存在: {version_number}",
            )

        # 创建新版本（复制目标版本内容）
        new_version = await self.create_version(
            project_id=target_version.project_id,
            chapter_id=chapter_id,
            content=target_version.content,
            generation_method="reverted",
            change_notes=f"回滚到版本 {version_number}",
        )

        # create_version 内部已 commit
        return new_version


class RewriteStrategyService:
    """重写策略服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def should_rewrite(
        self,
        quality_result: dict[str, Any],
        rewrite_count: int = 0,
    ) -> dict[str, Any]:
        """
        决定是否需要重写。

        Args:
            quality_result: 质量评分结果
            rewrite_count: 已重写次数

        Returns:
            重写决策
        """
        max_rewrites = 3  # 最大重写次数

        # 强制重写条件
        critical_issues = [
            i for i in quality_result.get("issues", [])
            if i.get("severity") == "critical"
        ]

        if critical_issues and rewrite_count < max_rewrites:
            return {
                "need_rewrite": True,
                "reason": f"存在 {len(critical_issues)} 个严重问题",
                "strategy": "fix_critical",
            }

        # 基于评分决定
        overall_score = quality_result.get("overall_score", 0)

        if overall_score < 50 and rewrite_count < max_rewrites:
            return {
                "need_rewrite": True,
                "reason": f"质量评分过低: {overall_score}",
                "strategy": "complete_rewrite",
            }
        elif overall_score < 70 and rewrite_count < max_rewrites:
            return {
                "need_rewrite": True,
                "reason": f"质量评分未达标: {overall_score}",
                "strategy": "targeted_revision",
            }

        return {
            "need_rewrite": False,
            "reason": "质量合格",
            "strategy": None,
        }

    async def generate_rewrite_prompt(
        self,
        strategy: str,
        issues: list[dict],
        current_content: str,
    ) -> str:
        """
        生成重写提示词。

        Args:
            strategy: 重写策略
            issues: 问题列表
            current_content: 当前内容

        Returns:
            重写指令
        """
        if strategy == "fix_critical":
            critical_descriptions = [
                f"- {i['description']}: {i.get('suggestion', '')}"
                for i in issues
                if i.get("severity") == "critical"
            ]
            return f"""请修复以下严重问题：

{chr(10).join(critical_descriptions)}

原文：
{current_content}

请重写该章节，解决上述问题。保持原有的情节框架，只针对问题进行修改。"""

        elif strategy == "complete_rewrite":
            return f"""该章节质量不达标，需要完全重写。

原文：
{current_content}

请重新创作该章节，确保：
1. 情节连贯，逻辑清晰
2. 人物行为符合性格设定
3. 有适当的伏笔和铺垫
4. 语言生动流畅"""

        elif strategy == "targeted_revision":
            issue_descriptions = [
                f"- {i['description']}: {i.get('suggestion', '')}"
                for i in issues[:5]  # 最多处理前5个问题
            ]
            return f"""请根据以下建议进行修订：

{chr(10).join(issue_descriptions)}

原文：
{current_content}

请修订该章节，重点解决上述问题。"""

        return "请根据质量报告重写该章节。"


class QualityReportExportService:
    """质量报告导出服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def export_report(
        self,
        report_id: str,
        format: str = "json",
    ) -> dict[str, Any] | str:
        """
        导出质量报告。

        Args:
            report_id: 报告 ID
            format: 导出格式 (json/markdown/text)

        Returns:
            导出的报告内容
        """
        result = await self.db.execute(
            select(QualityReport).where(QualityReport.id == report_id)
        )
        report = await result.scalar_one_or_none()

        if not report:
            raise AppException(
                code=ErrorCode.NOT_FOUND,
                message="质量报告不存在",
            )

        if format == "json":
            return self._to_json(report)
        elif format == "markdown":
            return self._to_markdown(report)
        elif format == "text":
            return self._to_text(report)
        else:
            raise ValueError(f"不支持的格式: {format}")

    def _to_json(self, report: QualityReport) -> dict[str, Any]:
        """转换为 JSON 格式。"""
        return {
            "report_id": report.id,
            "project_id": report.project_id,
            "chapter_id": report.chapter_id,
            "chapter_number": report.chapter_number,
            "overall_score": report.overall_score,
            "dimension_scores": report.dimension_scores,
            "issues": report.issues,
            "violated_rules": report.violated_rules,
            "suggestions": report.suggestions,
            "is_passed": report.is_passed,
            "needs_rewrite": report.needs_rewrite,
            "version": report.version,
            "created_at": report.created_at.isoformat() if report.created_at else None,
        }

    def _to_markdown(self, report: QualityReport) -> str:
        """转换为 Markdown 格式。"""
        lines = [
            f"# 质量报告 - 第 {report.chapter_number} 章",
            "",
            f"**综合评分**: {report.overall_score:.1f}/100",
            f"**是否通过**: {'✅ 通过' if report.is_passed else '❌ 未通过'}",
            f"**版本**: {report.version}",
            f"**生成时间**: {report.created_at.strftime('%Y-%m-%d %H:%M') if report.created_at else 'N/A'}",
            "",
            "## 各维度评分",
        ]

        for dim, score in report.dimension_scores.items():
            lines.append(f"- **{dim}**: {score:.1f}/100")

        lines.extend([
            "",
            "## 发现的问题",
        ])

        if report.issues:
            for i, issue in enumerate(report.issues, 1):
                lines.extend([
                    f"{i}. **{issue.get('type', 'Unknown')}** ({issue.get('severity', 'unknown')})",
                    f"   - {issue.get('description', '')}",
                ])
                if issue.get("suggestion"):
                    lines.append(f"   - 建议: {issue['suggestion']}")
                lines.append("")
        else:
            lines.append("未发现问题 ✅")
            lines.append("")

        if report.suggestions:
            lines.extend([
                "## 改进建议",
                "",
            ])
            for suggestion in report.suggestions:
                lines.append(f"- {suggestion}")
            lines.append("")

        return "\n".join(lines)

    def _to_text(self, report: QualityReport) -> str:
        """转换为纯文本格式。"""
        lines = [
            f"质量报告 - 第 {report.chapter_number} 章",
            "=" * 40,
            f"综合评分: {report.overall_score:.1f}/100",
            f"是否通过: {'是' if report.is_passed else '否'}",
            f"版本: {report.version}",
            "",
            "各维度评分:",
        ]

        for dim, score in report.dimension_scores.items():
            lines.append(f"  {dim}: {score:.1f}")

        lines.extend([
            "",
            "发现的问题:",
        ])

        if report.issues:
            for issue in report.issues:
                lines.append(f"  - [{issue.get('severity', 'unknown')}] {issue.get('description', '')}")
        else:
            lines.append("  无")

        return "\n".join(lines)


class QualityMetricsService:
    """质量指标统计服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_project_metrics(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """
        获取项目质量指标。

        Args:
            project_id: 项目 ID

        Returns:
            质量指标
        """
        # 统计章节数
        chapter_result = await self.db.execute(
            select(func.count(Chapter.id))
            .where(
                Chapter.project_id == project_id,
                Chapter.deleted_at.is_(None),
            )
        )
        total_chapters = (await chapter_result.scalar_one()) or 0

        # 统计已审核章节数
        report_result = await self.db.execute(
            select(func.count(QualityReport.id))
            .where(QualityReport.project_id == project_id)
        )
        reviewed_chapters = (await report_result.scalar_one()) or 0

        # 计算平均分
        avg_score_result = await self.db.execute(
            select(func.avg(QualityReport.overall_score))
            .where(QualityReport.project_id == project_id)
        )
        average_score = (await avg_score_result.scalar_one()) or 0.0

        # 计算通过率
        passed_result = await self.db.execute(
            select(func.count(QualityReport.id))
            .where(
                QualityReport.project_id == project_id,
                QualityReport.is_passed == True,
            )
        )
        passed_count = (await passed_result.scalar_one()) or 0
        passed_rate = (passed_count / reviewed_chapters * 100) if reviewed_chapters > 0 else 0.0

        # 统计常见问题
        issues_result = await self.db.execute(
            select(QualityReport)
            .where(QualityReport.project_id == project_id)
        )
        scalars_result = await issues_result.scalars()

        reports = await scalars_result.all()

        issue_counts = {}
        for report in reports:
            if report.issues:
                for issue in report.issues:
                    issue_type = issue.get("type", "unknown")
                    issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1

        common_issues = [
            {"type": k, "count": v}
            for k, v in sorted(issue_counts.items(), key=lambda x: -x[1])[:5]
        ]

        # 计算改进趋势（按版本号分组）
        trend_result = await self.db.execute(
            select(
                QualityReport.version,
                func.avg(QualityReport.overall_score),
            )
            .where(QualityReport.project_id == project_id)
            .group_by(QualityReport.version)
            .order_by(QualityReport.version)
        )
        improvement_trends = [
            {"version": v, "avg_score": float(s)}
            for v, s in await trend_result.all()
        ]

        return {
            "project_id": project_id,
            "total_chapters": total_chapters,
            "reviewed_chapters": reviewed_chapters,
            "average_score": round(average_score, 2),
            "passed_rate": round(passed_rate, 2),
            "common_issues": common_issues,
            "improvement_trends": improvement_trends,
        }


class ReaderFeedbackService:
    """读者反馈服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_feedback(
        self,
        project_id: str,
        chapter_id: str,
        source: str,
        rating: int | None = None,
        feedback_text: str | None = None,
        sentiment: str | None = None,
        tags: list[str] | None = None,
    ) -> ReaderFeedback:
        """
        创建读者反馈。

        Args:
            project_id: 项目 ID
            chapter_id: 章节 ID
            source: 反馈来源
            rating: 评分 1-5
            feedback_text: 反馈内容
            sentiment: 情感倾向
            tags: 标签

        Returns:
            创建的反馈对象
        """
        feedback = ReaderFeedback(
            id=str(uuid.uuid4()),
            project_id=project_id,
            chapter_id=chapter_id,
            source=source,
            rating=rating,
            feedback_text=feedback_text,
            sentiment=sentiment,
            tags=tags or [],
            is_processed=False,
        )

        self.db.add(feedback)
        await self.db.commit()
        await self.db.refresh(feedback)

        logger.info(f"创建读者反馈: chapter_id={chapter_id}, source={source}")
        return feedback

    async def get_chapter_feedback(
        self,
        chapter_id: str,
        include_processed: bool = False,
    ) -> list[ReaderFeedback]:
        """
        获取章节的读者反馈。

        Args:
            chapter_id: 章节 ID
            include_processed: 是否包含已处理的反馈

        Returns:
            反馈列表
        """
        query = select(ReaderFeedback).where(ReaderFeedback.chapter_id == chapter_id)

        if not include_processed:
            query = query.where(ReaderFeedback.is_processed == False)

        result = await self.db.execute(
            query.order_by(ReaderFeedback.created_at.desc())
        )
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def get_feedback_summary(
        self,
        project_id: str,
        limit: int = 50,
    ) -> dict[str, Any]:
        """
        获取项目反馈摘要。

        Args:
            project_id: 项目 ID
            limit: 返回数量限制

        Returns:
            反馈摘要
        """
        result = await self.db.execute(
            select(ReaderFeedback)
            .where(ReaderFeedback.project_id == project_id)
            .order_by(ReaderFeedback.created_at.desc())
            .limit(limit)
        )
        scalars_result = await result.scalars()

        feedbacks = await scalars_result.all()

        # 统计
        total_count = len(feedbacks)
        rated_count = sum(1 for f in feedbacks if f.rating is not None)
        avg_rating = (
            sum(f.rating for f in feedbacks if f.rating) / rated_count
            if rated_count > 0
            else 0
        )

        # 情感分布
        sentiment_counts = {}
        for f in feedbacks:
            if f.sentiment:
                sentiment_counts[f.sentiment] = sentiment_counts.get(f.sentiment, 0) + 1

        # 标签聚合
        all_tags = []
        for f in feedbacks:
            if f.tags:
                all_tags.extend(f.tags)

        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

        return {
            "project_id": project_id,
            "total_feedbacks": total_count,
            "rated_count": rated_count,
            "average_rating": round(avg_rating, 2),
            "sentiment_distribution": sentiment_counts,
            "common_tags": sorted(
                [{"tag": k, "count": v} for k, v in tag_counts.items()],
                key=lambda x: -x["count"]
            )[:10],
        }


# ========== 别名类（用于向后兼容和测试） ==========

class QualityService:
    """
    质量服务别名类（向后兼容）。

    整合所有质量相关服务的入口。
    """

    def __init__(self, db: AsyncSession) -> None:
        """初始化质量服务。"""
        self.db = db
        self.rule_service = QualityRuleService(db)
        self.scoring_service = QualityScoringService(db)
        self.version_service = ChapterVersionService(db)
        self.rewrite_service = RewriteStrategyService(db)
        self.export_service = QualityReportExportService(db)
        self.metrics_service = QualityMetricsService(db)
        self.feedback_service = ReaderFeedbackService(db)

    async def init_default_rules(self, project_id: str | None = None) -> list[QualityRule]:
        """初始化默认质量规则。"""
        return await self.rule_service.init_default_rules(project_id)

    async def calculate_score(
        self,
        chapter_id: str,
        content: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """计算章节质量评分。"""
        return await self.scoring_service.calculate_score(chapter_id, content, context)

    async def create_version(
        self,
        project_id: str,
        chapter_id: str,
        content: str,
        generation_method: str,
        quality_report_id: str | None = None,
        change_notes: str | None = None,
        trace_id: str | None = None,
    ) -> ChapterVersion:
        """创建新章节版本。"""
        return await self.version_service.create_version(
            project_id,
            chapter_id,
            content,
            generation_method,
            quality_report_id,
            change_notes,
            trace_id,
        )

    async def should_rewrite(
        self,
        quality_result: dict[str, Any],
        rewrite_count: int = 0,
    ) -> dict[str, Any]:
        """决定是否需要重写。"""
        return await self.rewrite_service.should_rewrite(quality_result, rewrite_count)

    async def get_project_metrics(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """获取项目质量指标。"""
        return await self.metrics_service.get_project_metrics(project_id)
