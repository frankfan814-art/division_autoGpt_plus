"""成本预算控制器 - BudgetController。

提供实时成本控制和预算熔断机制。
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from src.config import settings
from src.monitoring.cost_tracker import CostTracker, get_cost_tracker
from src.utils.token_counter import get_token_counter

logger = logging.getLogger(__name__)


class BudgetAction(str, Enum):
    """预算动作。"""

    PROCEED = "proceed"  # 继续
    WARN = "warn"  # 警告但继续
    DOWNGRADE = "downgrade"  # 降级模型
    STOP = "stop"  # 停止执行


@dataclass
class BudgetDecision:
    """预算决策。"""

    action: BudgetAction
    reason: str
    suggested_model: str | None = None
    suggested_max_tokens: int | None = None
    estimated_cost: float = 0
    current_cost: float = 0
    budget_limit: float = 0


class BudgetController:
    """
    成本预算控制器。

    功能：
    1. 调用前预估成本
    2. 检查预算限制
    3. 决定是否继续/降级/停止
    4. 记录实际成本
    """

    def __init__(self) -> None:
        """初始化预算控制器。"""
        self._cost_tracker = get_cost_tracker()
        self._token_counter = get_token_counter()

    async def pre_flight_check(
        self,
        messages: list[dict[str, str]],
        model: str,
        max_tokens: int,
        project_id: str,
        engine_id: str,
    ) -> BudgetDecision:
        """
        调用前预算检查。

        Args:
            messages: 消息列表
            model: 模型名称
            max_tokens: 最大输出 token 数
            project_id: 项目 ID
            engine_id: 引擎 ID

        Returns:
            预算决策
        """
        # 1. 估算输入 token
        prompt_tokens = self._token_counter.count_messages_tokens(messages)

        # 2. 估算输出 token（假设使用 80% 的 max_tokens）
        estimated_completion = int(max_tokens * 0.8)

        # 3. 估算成本
        cost_info = self._token_counter.estimate_cost(
            prompt_tokens=prompt_tokens,
            completion_tokens=estimated_completion,
            model=model,
        )

        estimated_cost = cost_info["total_cost"]

        logger.info(
            f"成本预估: engine={engine_id}, "
            f"prompt_tokens={prompt_tokens}, "
            f"estimated_completion={estimated_completion}, "
            f"estimated_cost={estimated_cost:.4f} 元"
        )

        # 4. 获取当前项目成本
        stats = await self._cost_tracker.get_project_cost(project_id)
        current_cost = stats.get("total_cost", 0)

        # 5. 检查预算
        daily_budget = settings.COST_BUDGET_DAILY
        chapter_budget = settings.COST_BUDGET_PER_CHAPTER

        # 5.1 检查是否超日预算
        if current_cost >= daily_budget:
            return BudgetDecision(
                action=BudgetAction.STOP,
                reason=f"已达到日预算上限: {current_cost:.2f}/{daily_budget:.2f} 元",
                estimated_cost=estimated_cost,
                current_cost=current_cost,
                budget_limit=daily_budget,
            )

        # 5.2 检查本次调用是否会超预算
        if current_cost + estimated_cost > daily_budget:
            over = (current_cost + estimated_cost) - daily_budget
            return BudgetDecision(
                action=BudgetAction.DOWNGRADE,
                reason=f"本次调用将超日预算 {over:.2f} 元，建议降级模型",
                suggested_model=settings.LLM_FALLBACK_MODEL,
                estimated_cost=estimated_cost,
                current_cost=current_cost,
                budget_limit=daily_budget,
            )

        # 5.3 检查是否接近预算（80% 警告）
        if current_cost >= daily_budget * 0.8:
            return BudgetDecision(
                action=BudgetAction.WARN,
                reason=f"接近日预算上限: {current_cost:.2f}/{daily_budget:.2f} 元",
                estimated_cost=estimated_cost,
                current_cost=current_cost,
                budget_limit=daily_budget,
            )

        # 6. 通过检查
        return BudgetDecision(
            action=BudgetAction.PROCEED,
            reason="预算充足",
            estimated_cost=estimated_cost,
            current_cost=current_cost,
            budget_limit=daily_budget,
        )

    async def post_flight_record(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        project_id: str,
        engine_id: str,
        chapter_number: int | None = None,
    ) -> None:
        """
        调用后记录成本。

        Args:
            model: 模型名称
            prompt_tokens: 输入 token 数
            completion_tokens: 输出 token 数
            project_id: 项目 ID
            engine_id: 引擎 ID
            chapter_number: 章节号
        """
        record = await self._cost_tracker.track(
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            project_id=project_id,
            engine_id=engine_id,
            chapter_number=chapter_number,
        )

        logger.info(
            f"成本记录: engine={engine_id}, "
            f"tokens={prompt_tokens}+{completion_tokens}, "
            f"cost={record.cost:.4f} 元"
        )

    async def get_project_budget_status(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """
        获取项目预算状态。

        Args:
            project_id: 项目 ID

        Returns:
            预算状态信息
        """
        stats = await self._cost_tracker.get_project_cost(project_id)
        current_cost = stats.get("total_cost", 0)

        daily_budget = settings.COST_BUDGET_DAILY
        usage_ratio = current_cost / daily_budget if daily_budget > 0 else 0

        return {
            "project_id": project_id,
            "current_cost": round(current_cost, 2),
            "daily_budget": daily_budget,
            "usage_ratio": round(usage_ratio, 4),
            "remaining": round(max(0, daily_budget - current_cost), 2),
            "status": self._get_budget_status(usage_ratio),
        }

    def _get_budget_status(self, usage_ratio: float) -> str:
        """
        获取预算状态。

        Args:
            usage_ratio: 使用率（0-1）

        Returns:
            状态字符串
        """
        if usage_ratio >= 1.0:
            return "exceeded"
        elif usage_ratio >= 0.9:
            return "critical"
        elif usage_ratio >= 0.8:
            return "warning"
        else:
            return "healthy"


# 全局实例
_budget_controller: "BudgetController | None" = None


def get_budget_controller() -> BudgetController:
    """
    获取全局预算控制器实例。

    Returns:
        BudgetController 实例
    """
    global _budget_controller
    if _budget_controller is None:
        _budget_controller = BudgetController()
    return _budget_controller
