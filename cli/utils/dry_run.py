"""CLI 干跑（dry-run）增强工具。

提供更完善的干跑模式功能：
- 输入数据验证
- Token 使用估算
- 成本估算
- 执行计划展示
- 项目状态验证
"""

import asyncio
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.engines import get_registry
from src.services.foundation_validator import FoundationValidatorService, ValidationSeverity
from src.monitoring.cost_tracker import get_cost_tracker, ModelTier
from src.prompts.token_counter import estimate_token_count
from src.db.session import get_session


@dataclass
class DryRunResult:
    """干跑结果。"""
    is_valid: bool
    engine_id: str
    project_id: str
    validation_results: dict[str, Any]
    estimated_tokens: dict[str, int] | None
    estimated_cost: dict[str, Any] | None
    execution_plan: dict[str, Any]
    warnings: list[str]
    info: list[str]


class DryRunAnalyzer:
    """干跑分析器。"""

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化分析器。

        Args:
            db: 数据库会话
        """
        self.db = db
        self.registry = get_registry()
        self.validator = FoundationValidatorService(db)
        self.cost_tracker = get_cost_tracker()

    async def analyze_engine_execution(
        self,
        engine_id: str,
        project_id: str,
        input_data: dict[str, Any],
        model_config: dict[str, Any],
    ) -> DryRunResult:
        """
        分析引擎执行。

        Args:
            engine_id: 引擎 ID
            project_id: 项目 ID
            input_data: 输入数据
            model_config: 模型配置

        Returns:
            干跑结果
        """
        warnings = []
        info = []
        is_valid = True

        # 1. 验证引擎存在
        if not self.registry.exists(engine_id):
            return DryRunResult(
                is_valid=False,
                engine_id=engine_id,
                project_id=project_id,
                validation_results={"error": "引擎不存在"},
                estimated_tokens=None,
                estimated_cost=None,
                execution_plan={},
                warnings=[],
                info=[],
            )

        # 获取引擎元数据
        metadata = self.registry.get_metadata(engine_id)

        # 2. 检查依赖
        deps = self.registry.get_dependencies(engine_id)
        missing_deps = []
        if deps:
            for dep in deps:
                if not self.registry.exists(dep):
                    missing_deps.append(dep)

        if missing_deps:
            is_valid = False
            warnings.append(f"缺少依赖引擎: {', '.join(missing_deps)}")

        # 3. 验证输入数据
        validation_results = await self._validate_input(engine_id, input_data, project_id)

        if validation_results.get("errors"):
            is_valid = False

        # 4. 估算 Token 使用
        estimated_tokens = await self._estimate_tokens(engine_id, input_data, project_id, model_config)

        # 5. 估算成本
        estimated_cost = await self._estimate_cost(model_config, estimated_tokens)

        # 6. 生成执行计划
        execution_plan = await self._generate_execution_plan(engine_id, project_id)

        # 7. 验证项目状态
        project_warnings = await self._validate_project_state(project_id, engine_id)
        warnings.extend(project_warnings)

        return DryRunResult(
            is_valid=is_valid,
            engine_id=engine_id,
            project_id=project_id,
            validation_results=validation_results,
            estimated_tokens=estimated_tokens,
            estimated_cost=estimated_cost,
            execution_plan=execution_plan,
            warnings=warnings,
            info=info,
        )

    async def _validate_input(
        self,
        engine_id: str,
        input_data: dict[str, Any],
        project_id: str,
    ) -> dict[str, Any]:
        """验证输入数据。"""
        try:
            result = await self.validator.validate_with_warnings(engine_id, input_data, project_id)
            return result
        except Exception as e:
            return {
                "errors": [{"field": "validation", "message": str(e)}],
                "warnings": [],
                "info": [],
                "is_valid": False,
            }

    async def _estimate_tokens(
        self,
        engine_id: str,
        input_data: dict[str, Any],
        project_id: str,
        model_config: dict[str, Any],
    ) -> dict[str, int] | None:
        """估算 Token 使用量。"""
        try:
            # 获取模板名称
            metadata = self.registry.get_metadata(engine_id)
            template_name = metadata.get("template_name")
            if not template_name:
                return None

            # 构建模板变量（简化版）
            template_vars = {
                "input": input_data,
                "project_id": project_id,
            }

            # 估算输入 Token
            input_text = str(template_vars)
            input_tokens = estimate_token_count(input_text)

            # 估算输出 Token（基于引擎类型）
            engine_category = metadata.get("category", "")
            if "generation" in engine_category:
                # 生成引擎通常输出更多
                output_tokens = int(input_tokens * 2)
            elif "planning" in engine_category:
                # 规划引擎输出中等
                output_tokens = int(input_tokens * 1.5)
            else:
                # 基础设定引擎输出较少
                output_tokens = int(input_tokens * 0.5)

            return {
                "input": input_tokens,
                "output": output_tokens,
                "total": input_tokens + output_tokens,
            }
        except Exception:
            return None

    async def _estimate_cost(
        self,
        model_config: dict[str, Any],
        estimated_tokens: dict[str, int] | None,
    ) -> dict[str, Any] | None:
        """估算成本。"""
        if not estimated_tokens:
            return None

        try:
            model = model_config.get("model", "qwen-plus")
            cost = self.cost_tracker._calculate_cost(
                model,
                estimated_tokens["input"],
                estimated_tokens["output"],
            )

            return {
                "model": model,
                "input_tokens": estimated_tokens["input"],
                "output_tokens": estimated_tokens["output"],
                "total_tokens": estimated_tokens["total"],
                "estimated_cost": round(cost, 4),
                "currency": "CNY",
            }
        except Exception:
            return None

    async def _generate_execution_plan(
        self,
        engine_id: str,
        project_id: str,
    ) -> dict[str, Any]:
        """生成执行计划。"""
        metadata = self.registry.get_metadata(engine_id)

        # 获取依赖链
        deps = self.registry.get_dependencies(engine_id)
        dependents = self.registry.get_dependents(engine_id)

        return {
            "engine": {
                "id": engine_id,
                "name": metadata.get("engine_name", ""),
                "version": metadata.get("engine_version", ""),
                "category": metadata.get("category", ""),
            },
            "dependencies": deps or [],
            "dependents": dependents or [],
            "estimated_duration_minutes": metadata.get("estimated_duration", 5),
            "default_model": metadata.get("default_model", "qwen-plus"),
            "default_temperature": metadata.get("default_temperature", 0.7),
        }

    async def _validate_project_state(
        self,
        project_id: str,
        engine_id: str,
    ) -> list[str]:
        """验证项目状态。"""
        warnings = []

        try:
            # 检查项目的数据质量
            quality_score = await self.validator.calculate_data_quality_score(project_id)

            if quality_score["overall"] < 50:
                warnings.append(
                    f"项目数据质量较低 (综合评分: {quality_score['overall']:.1f}/100)，"
                    f"建议完善基础设定数据"
                )
            elif quality_score["overall"] < 70:
                warnings.append(
                    f"项目数据质量中等 (综合评分: {quality_score['overall']:.1f}/100)"
                )

            # 检查引擎依赖的数据是否存在
            deps = self.registry.get_dependencies(engine_id)
            if deps:
                from src.models.project import Project

                result = await self.db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()

                if project and project.foundation_data:
                    completed_engines = set(project.foundation_data.keys())
                    missing = [d for d in deps if d not in completed_engines]
                    if missing:
                        warnings.append(
                            f"依赖引擎尚未执行: {', '.join(missing)}"
                        )
        except Exception:
            pass

        return warnings


async def perform_dry_run(
    engine_id: str,
    project_id: str,
    input_data: dict[str, Any],
    model_config: dict[str, Any],
) -> DryRunResult:
    """
    执行干跑分析。

    Args:
        engine_id: 引擎 ID
        project_id: 项目 ID
        input_data: 输入数据
        model_config: 模型配置

    Returns:
        干跑结果
    """
    async for db in get_session():
        analyzer = DryRunAnalyzer(db)
        return await analyzer.analyze_engine_execution(
            engine_id,
            project_id,
            input_data,
            model_config,
        )


def format_dry_run_result(result: DryRunResult) -> str:
    """
    格式化干跑结果为可读文本。

    Args:
        result: 干跑结果

    Returns:
        格式化的文本
    """
    lines = []

    lines.append("=" * 60)
    lines.append("干跑分析结果")
    lines.append("=" * 60)

    # 基本信息
    lines.append(f"\n引擎: {result.engine_id}")
    lines.append(f"项目: {result.project_id}")
    lines.append(f"状态: {'✓ 验证通过' if result.is_valid else '✗ 验证失败'}")

    # 执行计划
    if result.execution_plan:
        plan = result.execution_plan
        lines.append("\n--- 执行计划 ---")
        if "engine" in plan:
            engine_info = plan["engine"]
            lines.append(f"名称: {engine_info.get('name', 'N/A')}")
            lines.append(f"版本: {engine_info.get('version', 'N/A')}")
            lines.append(f"分类: {engine_info.get('category', 'N/A')}")

        if plan.get("dependencies"):
            lines.append(f"依赖引擎: {', '.join(plan['dependencies'])}")
        else:
            lines.append("依赖引擎: 无")

        if plan.get("dependents"):
            lines.append("被依赖: " + ", ".join(plan["dependents"][:5]))
            if len(plan["dependents"]) > 5:
                lines.append(f"  (还有 {len(plan['dependents']) - 5} 个...)")

        lines.append(f"预计耗时: {plan.get('estimated_duration_minutes', 5)} 分钟")
        lines.append(f"默认模型: {plan.get('default_model', 'qwen-plus')}")

    # 验证结果
    if result.validation_results:
        lines.append("\n--- 输入验证 ---")
        vr = result.validation_results

        if vr.get("errors"):
            lines.append(f"错误 ({len(vr['errors'])}):")
            for error in vr["errors"]:
                lines.append(f"  ✗ {error.get('field', 'unknown')}: {error.get('message', '')}")

        if vr.get("warnings"):
            lines.append(f"警告 ({len(vr['warnings'])}):")
            for warning in vr["warnings"]:
                lines.append(f"  ⚠ {warning.get('field', 'unknown')}: {warning.get('message', '')}")

        if vr.get("info"):
            lines.append(f"提示 ({len(vr['info'])}):")
            for info in vr["info"][:3]:
                lines.append(f"  ℹ {info.get('field', 'unknown')}: {info.get('message', '')}")
            if len(vr["info"]) > 3:
                lines.append(f"  (还有 {len(vr['info']) - 3} 条...)")

    # Token 估算
    if result.estimated_tokens:
        lines.append("\n--- Token 估算 ---")
        tokens = result.estimated_tokens
        lines.append(f"输入: ~{tokens['input']:,} tokens")
        lines.append(f"输出: ~{tokens['output']:,} tokens")
        lines.append(f"总计: ~{tokens['total']:,} tokens")

    # 成本估算
    if result.estimated_cost:
        lines.append("\n--- 成本估算 ---")
        cost = result.estimated_cost
        lines.append(f"模型: {cost['model']}")
        lines.append(f"预计成本: ¥{cost['estimated_cost']:.4f}")

    # 警告和提示
    if result.warnings:
        lines.append("\n--- 警告 ---")
        for warning in result.warnings:
            lines.append(f"⚠ {warning}")

    if result.info:
        lines.append("\n--- 提示 ---")
        for info in result.info:
            lines.append(f"ℹ {info}")

    lines.append("\n" + "=" * 60)
    lines.append("提示: 移除 --dry-run 选项以实际执行引擎")
    lines.append("=" * 60)

    return "\n".join(lines)
