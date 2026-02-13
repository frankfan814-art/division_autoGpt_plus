"""Token 计数器 - 支持 Qwen 模型的准确计数。

优先级：
1. Qwen tokenizer (transformers) - 最准确
2. tiktoken fallback - 次优
3. 字符估算 - 保底
"""

import logging
from typing import Any

from src.config import settings

logger = logging.getLogger(__name__)


class TokenCounter:
    """
    Token 计数器 - 支持 Qwen 模型的准确计数。

    方案优先级：
    1. Qwen tokenizer（transformers）- 最准确
    2. tiktoken fallback - 次优
    3. 字符估算 - 保底
    """

    def __init__(self) -> None:
        """初始化 Token 计数器。"""
        self._tokenizer: Any = None
        self._method: str = "unknown"

    def _init_qwen_tokenizer(self) -> Any:
        """
        初始化 Qwen tokenizer。

        Returns:
            Qwen tokenizer 实例
        """
        try:
            from transformers import AutoTokenizer

            # Qwen2.5 的 tokenizer
            model_path = "Qwen/Qwen2.5-7B-Instruct"
            tokenizer = AutoTokenizer.from_pretrained(
                model_path,
                trust_remote_code=True,
            )
            logger.info(f"使用 Qwen tokenizer: {model_path}")
            return tokenizer
        except Exception as e:
            logger.warning(f"Qwen tokenizer 初始化失败: {e}")
            return None

    def _init_tiktoken_fallback(self) -> Any:
        """
        初始化 tiktoken fallback。

        Returns:
            tiktoken encoding 实例
        """
        try:
            import tiktoken

            # 使用 cl100k_base 作为近似（虽然不完美）
            encoding = tiktoken.get_encoding("cl100k_base")
            logger.info("使用 tiktoken cl100k_base fallback")
            return encoding
        except Exception as e:
            logger.warning(f"tiktoken 初始化失败: {e}")
            return None

    @property
    def tokenizer(self) -> Any:
        """
        获取 tokenizer 实例（懒加载）。

        Returns:
            tokenizer 实例
        """
        if self._tokenizer is None:
            # 优先尝试 Qwen tokenizer
            self._tokenizer = self._init_qwen_tokenizer()
            self._method = "qwen"

            # 回退到 tiktoken
            if self._tokenizer is None:
                self._tokenizer = self._init_tiktoken_fallback()
                self._method = "tiktoken"

        return self._tokenizer

    def count_tokens(self, text: str) -> int:
        """
        计算文本的 token 数量。

        Args:
            text: 待计数的文本

        Returns:
            token 数量
        """
        # 处理空字符串和纯空格
        if not text or text.isspace():
            return 0

        try:
            tokenizer = self.tokenizer
            if tokenizer is None:
                raise ValueError("tokenizer 不可用")

            if self._method == "qwen":
                # Qwen tokenizer
                tokens = tokenizer.encode(text, add_special_tokens=False)
                return len(tokens)
            elif self._method == "tiktoken":
                # tiktoken encoding
                return len(tokenizer.encode(text))
            else:
                raise ValueError(f"未知计数方法: {self._method}")

        except Exception as e:
            logger.warning(f"Token 计数失败，使用字符估算: {e}")
            # 保底估算：中文约 1.5 字符 = 1 token，英文约 4 字符 = 1 token
            # 简化为 2 字符 = 1 token
            return len(text) // 2

    def count_messages_tokens(self, messages: list[dict[str, str]]) -> int:
        """
        计算消息列表的 token 数量。

        Args:
            messages: 消息列表

        Returns:
            总 token 数量
        """
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            # 每条消息额外添加 4 tokens（role、format 等）
            total += self.count_tokens(content) + 4
        return total

    def estimate_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        model: str | None = None,
    ) -> dict[str, Any]:
        """
        估算调用成本。

        Args:
            prompt_tokens: 输入 token 数
            completion_tokens: 输出 token 数
            model: 模型名称

        Returns:
            成本信息字典，包含:
            - input_cost: 输入成本
            - output_cost: 输出成本
            - total_cost: 总成本
            - tier: 模型层级
        """
        from src.monitoring.cost_tracker import MODEL_PRICING, ModelTier, MODEL_TIER_MAPPING

        model = model or settings.LLM_DEFAULT_MODEL
        tier = MODEL_TIER_MAPPING.get(model, ModelTier.STANDARD)
        pricing = MODEL_PRICING.get(tier, MODEL_PRICING[ModelTier.STANDARD])

        input_cost = (prompt_tokens / 1000) * pricing["input"]
        output_cost = (completion_tokens / 1000) * pricing["output"]
        total_cost = input_cost + output_cost

        return {
            "input_cost": round(input_cost, 6),
            "output_cost": round(output_cost, 6),
            "total_cost": round(total_cost, 6),
            "tier": tier.value,
        }

    def get_method(self) -> str:
        """
        获取当前使用的计数方法。

        Returns:
            计数方法名称（qwen/tiktoken/unknown）
        """
        # 确保 tokenizer 已初始化
        _ = self.tokenizer
        return self._method


# 全局单例
_token_counter: "TokenCounter | None" = None


def get_token_counter() -> TokenCounter:
    """
    获取全局 Token 计数器实例。

    Returns:
        TokenCounter 实例
    """
    global _token_counter
    if _token_counter is None:
        _token_counter = TokenCounter()
    return _token_counter
