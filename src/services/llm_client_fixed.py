"""LLM 客户端 - 封装阿里云百炼 API（兼容 OpenAI 协议）。

修复版本：解决流式输出 bug 和其他问题。
"""

import asyncio
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncGenerator

import httpx
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError

from src.config import settings

logger = logging.getLogger(__name__)


class ModelTier(str, Enum):
    """模型层级。"""

    CREATIVE = "creative"  # 创意旗舰模型（qwen3-max）
    DEFAULT = "default"  # 默认主力模型（qwen-plus）
    FALLBACK = "fallback"  # 降级模型（qwen-flash）


@dataclass
class ModelConfig:
    """模型配置。"""

    model: str
    temperature: float = 0.7
    max_tokens: int = 4096
    top_p: float = 0.9
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
        }


@dataclass
class LLMResponse:
    """LLM 响应。"""

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    finish_reason: str | None = None
    raw_response: Any = None


@dataclass
class StreamChunk:
    """流式输出块。"""

    delta: str  # 增量内容
    content: str  # 累积完整内容
    finish_reason: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMClient:
    """LLM 客户端 - 封装阿里云百炼 API。"""

    # 模型降级链
    FALLBACK_CHAIN = {
        ModelTier.CREATIVE: [
            settings.LLM_CREATIVE_MODEL,
            settings.LLM_DEFAULT_MODEL,
            settings.LLM_FALLBACK_MODEL,
        ],
        ModelTier.DEFAULT: [settings.LLM_DEFAULT_MODEL, settings.LLM_FALLBACK_MODEL],
        ModelTier.FALLBACK: [settings.LLM_FALLBACK_MODEL],
    }

    # 重试配置
    MAX_RETRIES = 3
    BASE_DELAY = 1.0  # 秒
    MAX_DELAY = 30.0  # 秒

    def __init__(self) -> None:
        """初始化 LLM 客户端。"""
        self._client: AsyncOpenAI | None = None
        self._client_kwargs = {
            "api_key": settings.DASHSCOPE_API_KEY,
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "timeout": httpx.Timeout(120.0, connect=30.0),
        }

    @property
    def client(self) -> AsyncOpenAI:
        """获取或创建 OpenAI 客户端实例。"""
        if self._client is None:
            self._client = AsyncOpenAI(**self._client_kwargs)
        return self._client

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        top_p: float = 0.9,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        response_format: dict[str, str] | None = None,
        stream: bool = False,
        retry_on_failure: bool = True,
    ) -> LLMResponse:
        """
        发起聊天请求。

        Args:
            messages: 消息列表
            model: 模型名称，默认使用 llm_default_model
            temperature: 温度参数
            max_tokens: 最大输出 token 数
            top_p: 核采样参数
            frequency_penalty: 频率惩罚
            presence_penalty: 存在惩罚
            response_format: 响应格式（如 {"type": "json_object"}）
            stream: 是否流式输出
            retry_on_failure: 失败时是否自动重试

        Returns:
            LLMResponse
        """
        model = model or settings.LLM_DEFAULT_MODEL

        params: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
            "frequency_penalty": frequency_penalty,
            "presence_penalty": presence_penalty,
            "stream": stream,  # 修复：确保 stream 参数传递
        }

        if response_format:
            params["response_format"] = response_format

        if retry_on_failure:
            return await self._chat_with_retry(params, model)

        return await self._do_chat(params)

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        top_p: float = 0.9,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        response_format: dict[str, str] | None = None,
        retry_on_failure: bool = True,
    ) -> AsyncGenerator[StreamChunk, None]:
        """
        发起流式聊天请求（生成器版本）。

        Args:
            messages: 消息列表
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大输出 token 数
            top_p: 核采样参数
            frequency_penalty: 频率惩罚
            presence_penalty: 存在惩罚
            response_format: 响应格式
            retry_on_failure: 失败时是否自动重试

        Yields:
            StreamChunk: 流式输出块
        """
        model = model or settings.LLM_DEFAULT_MODEL

        params: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
            "frequency_penalty": frequency_penalty,
            "presence_penalty": presence_penalty,
            "stream": True,  # 强制流式
        }

        if response_format:
            params["response_format"] = response_format

        if retry_on_failure:
            async for chunk in self._stream_with_retry(params, model):
                yield chunk
        else:
            async for chunk in self._do_stream(params):
                yield chunk

    async def _chat_with_retry(self, params: dict[str, Any], model: str) -> LLMResponse:
        """带重试的聊天请求。"""
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                response = await self._do_chat(params)
                if attempt > 0:
                    logger.info(f"LLM 请求成功（重试 {attempt} 次后）: model={model}")
                return response

            except RateLimitError as e:
                last_error = e
                delay = min(self.BASE_DELAY * (2**attempt), self.MAX_DELAY)
                logger.warning(f"LLM 请求被限流，{delay}秒后重试 (attempt {attempt + 1}/{self.MAX_RETRIES})")
                await asyncio.sleep(delay)

            except (APIConnectionError, APIError) as e:
                last_error = e
                if attempt < self.MAX_RETRIES - 1:
                    delay = min(self.BASE_DELAY * (2**attempt), self.MAX_DELAY)
                    logger.warning(f"LLM 请求失败，{delay}秒后重试 (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
                    await asyncio.sleep(delay)

        # 所有重试都失败，尝试降级模型
        if model != settings.LLM_FALLBACK_MODEL:
            logger.warning(f"所有重试失败，尝试降级模型: {model} -> {settings.LLM_FALLBACK_MODEL}")
            params["model"] = settings.LLM_FALLBACK_MODEL
            try:
                return await self._do_chat(params)
            except Exception as e:
                logger.error(f"降级模型也失败: {e}")

        raise last_error or APIError("LLM 请求失败，所有重试均耗尽")

    async def _stream_with_retry(
        self, params: dict[str, Any], model: str
    ) -> AsyncGenerator[StreamChunk, None]:
        """带重试的流式请求。"""
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                async for chunk in self._do_stream(params):
                    yield chunk
                return  # 成功完成，退出

            except RateLimitError as e:
                last_error = e
                delay = min(self.BASE_DELAY * (2**attempt), self.MAX_DELAY)
                logger.warning(f"LLM 流式请求被限流，{delay}秒后重试 (attempt {attempt + 1}/{self.MAX_RETRIES})")
                await asyncio.sleep(delay)

            except (APIConnectionError, APIError) as e:
                last_error = e
                if attempt < self.MAX_RETRIES - 1:
                    delay = min(self.BASE_DELAY * (2**attempt), self.MAX_DELAY)
                    logger.warning(f"LLM 流式请求失败，{delay}秒后重试 (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
                    await asyncio.sleep(delay)

        # 尝试降级模型
        if model != settings.LLM_FALLBACK_MODEL:
            logger.warning(f"所有重试失败，尝试降级模型: {model} -> {settings.LLM_FALLBACK_MODEL}")
            params["model"] = settings.LLM_FALLBACK_MODEL
            try:
                async for chunk in self._do_stream(params):
                    yield chunk
                return
            except Exception as e:
                logger.error(f"降级模型也失败: {e}")

        raise last_error or APIError("LLM 流式请求失败，所有重试均耗尽")

    async def _do_chat(self, params: dict[str, Any]) -> LLMResponse:
        """执行实际的聊天请求。"""
        model = params["model"]
        stream = params.get("stream", False)

        try:
            if stream:
                # 流式模式：收集完整响应
                full_content = ""
                prompt_tokens = 0
                completion_tokens = 0
                finish_reason = None

                # 修复：确保使用 stream=True 调用 API
                stream_response = await self.client.chat.completions.create(**params)

                async for chunk in stream_response:
                    if chunk.choices:
                        delta = chunk.choices[0].delta
                        if delta.content:
                            full_content += delta.content
                        if chunk.choices[0].finish_reason is not None:
                            finish_reason = chunk.choices[0].finish_reason

                    if hasattr(chunk, "usage") and chunk.usage:
                        prompt_tokens = chunk.usage.prompt_tokens or 0
                        completion_tokens = chunk.usage.completion_tokens or 0

                return LLMResponse(
                    content=full_content,
                    model=model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens,
                    finish_reason=finish_reason,
                )
            else:
                # 非流式模式
                response = await self.client.chat.completions.create(**params)

                return LLMResponse(
                    content=response.choices[0].message.content or "",
                    model=response.model,
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens,
                    finish_reason=response.choices[0].finish_reason,
                    raw_response=response,
                )

        except Exception as e:
            logger.error(f"LLM 请求异常: model={model}, error={e}")
            raise

    async def _do_stream(self, params: dict[str, Any]) -> AsyncGenerator[StreamChunk, None]:
        """执行流式请求（生成器版本）。"""
        model = params["model"]
        full_content = ""
        prompt_tokens = 0
        completion_tokens = 0

        try:
            # 修复：确保 stream=True 已在 params 中
            params["stream"] = True
            stream = await self.client.chat.completions.create(**params)

            async for chunk in stream:
                delta = ""
                finish_reason = None

                if chunk.choices:
                    choice_delta = chunk.choices[0].delta
                    if choice_delta.content:
                        delta = choice_delta.content
                        full_content += delta
                    if chunk.choices[0].finish_reason is not None:
                        finish_reason = chunk.choices[0].finish_reason

                if hasattr(chunk, "usage") and chunk.usage:
                    prompt_tokens = chunk.usage.prompt_tokens or 0
                    completion_tokens = chunk.usage.completion_tokens or 0

                yield StreamChunk(
                    delta=delta,
                    content=full_content,
                    finish_reason=finish_reason,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                )

        except Exception as e:
            logger.error(f"LLM 流式请求异常: model={model}, error={e}")
            raise

    async def embed(
        self,
        texts: list[str],
        model: str | None = None,
        dimensions: int | None = None,
    ) -> list[list[float]]:
        """
        文本向量化。

        Args:
            texts: 待向量化的文本列表
            model: 嵌入模型，默认使用 embedding_model
            dimensions: 向量维度

        Returns:
            向量列表
        """
        model = model or settings.EMBEDDING_MODEL
        dimensions = dimensions or settings.EMBEDDING_DIMENSIONS

        try:
            response = await self.client.embeddings.create(
                model=model,
                input=texts,
                dimensions=dimensions,
            )

            return [item.embedding for item in response.data]

        except Exception as e:
            logger.error(f"Embedding 请求异常: model={model}, error={e}")
            raise

    async def close(self) -> None:
        """关闭客户端连接。"""
        if self._client:
            await self._client.close()
            self._client = None

    async def __aenter__(self) -> "LLMClient":
        """异步上下文管理器入口。"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """异步上下文管理器退出。"""
        await self.close()


# 全局单例实例
_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """获取全局 LLM 客户端实例。"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
