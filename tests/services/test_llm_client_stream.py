"""测试 LLM 客户端流式输出修复。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from src.services.llm_client_fixed import LLMClient, StreamChunk


@pytest.fixture
def llm_client():
    """创建 LLM 客户端测试实例。"""
    return LLMClient()


@pytest.mark.asyncio
async def test_chat_with_stream_parameter(llm_client):
    """测试 chat 方法正确传递 stream 参数。"""
    # 模拟 OpenAI 客户端
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "测试响应"
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30
    mock_response.model = "qwen-plus"

    # 使用 PropertyMock 来模拟 client 属性
    mock_openai_client = MagicMock()
    mock_openai_client.chat.completions.create = AsyncMock(return_value=mock_response)

    with patch.object(type(llm_client), "client", new_callable=PropertyMock) as mock_client_prop:
        mock_client_prop.return_value = mock_openai_client

        # 测试 stream=False
        result = await llm_client.chat(
            messages=[{"role": "user", "content": "测试"}],
            stream=False,
        )

        # 验证调用参数
        call_args = mock_openai_client.chat.completions.create.call_args
        assert call_args[1]["stream"] is False, "stream=False 参数未正确传递"
        assert result.content == "测试响应"

    # 测试 stream=True
    mock_openai_client2 = MagicMock()
    mock_stream = AsyncMock()
    mock_chunks = [
        MagicMock(choices=[MagicMock(delta=MagicMock(content="你"))]),
        MagicMock(choices=[MagicMock(delta=MagicMock(content="好"))]),
        MagicMock(choices=[MagicMock(delta=MagicMock(content=""))], finish_reason="stop"),
    ]
    mock_stream.__aiter__ = AsyncMock(return_value=iter(mock_chunks))
    mock_openai_client2.chat.completions.create = AsyncMock(return_value=mock_stream)

    with patch.object(type(llm_client), "client", new_callable=PropertyMock) as mock_client_prop:
        mock_client_prop.return_value = mock_openai_client2

        result = await llm_client.chat(
            messages=[{"role": "user", "content": "测试"}],
            stream=True,
        )

        # 验证调用参数包含 stream=True
        call_args = mock_openai_client2.chat.completions.create.call_args
        assert call_args[1]["stream"] is True, "stream=True 参数未正确传递"
        assert result.content == "你好"


@pytest.mark.asyncio
async def test_chat_stream_generator(llm_client):
    """测试 chat_stream 生成器方法。"""
    # 模拟流式响应
    mock_stream = AsyncMock()
    mock_chunks = [
        MagicMock(
            choices=[MagicMock(delta=MagicMock(content="你"))],
            usage=None,
        ),
        MagicMock(
            choices=[MagicMock(delta=MagicMock(content="好"))],
            usage=None,
        ),
        MagicMock(
            choices=[MagicMock(delta=MagicMock(content=""))],
            usage=MagicMock(
                prompt_tokens=10,
                completion_tokens=20,
            ),
            finish_reason="stop",
        ),
    ]
    mock_stream.__aiter__ = AsyncMock(return_value=iter(mock_chunks))

    with patch.object(llm_client, "client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_stream)

        # 收集所有块
        chunks = []
        async for chunk in llm_client.chat_stream(
            messages=[{"role": "user", "content": "测试"}],
        ):
            chunks.append(chunk)

        # 验证
        assert len(chunks) == 3
        assert chunks[0].delta == "你"
        assert chunks[1].delta == "好"
        assert chunks[2].finish_reason == "stop"
        assert chunks[2].prompt_tokens == 10
        assert chunks[2].completion_tokens == 20

        # 验证调用参数包含 stream=True
        call_args = mock_client.chat.completions.create.call_args
        assert call_args[1]["stream"] is True


@pytest.mark.asyncio
async def test_stream_with_retry(llm_client):
    """测试流式请求重试机制。"""
    # 模拟第一次失败，第二次成功
    mock_stream = AsyncMock()
    mock_chunks = [
        MagicMock(
            choices=[MagicMock(delta=MagicMock(content="成功"))],
            usage=MagicMock(prompt_tokens=10, completion_tokens=20),
        ),
    ]
    mock_stream.__aiter__ = AsyncMock(return_value=iter(mock_chunks))

    call_count = 0

    async def side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            from openai import RateLimitError
            raise RateLimitError("Rate limit exceeded")
        return mock_stream

    with patch.object(llm_client, "client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(side_effect=side_effect)

        chunks = []
        async for chunk in llm_client.chat_stream(
            messages=[{"role": "user", "content": "测试"}],
        ):
            chunks.append(chunk)

        # 验证重试成功
        assert len(chunks) == 1
        assert chunks[0].delta == "成功"
        assert call_count == 2  # 第一次失败，第二次成功


@pytest.mark.asyncio
async def test_stream_parameter_not_lost(llm_client):
    """测试 stream 参数在重试时不会丢失。"""
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "响应"
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30
    mock_response.model = "qwen-plus"

    call_params = []

    async def track_call(**kwargs):
        call_params.append(kwargs)
        return mock_response

    with patch.object(llm_client, "client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(side_effect=track_call)

        # 测试重试场景
        await llm_client.chat(
            messages=[{"role": "user", "content": "测试"}],
            stream=True,
            retry_on_failure=True,
        )

        # 验证所有调用都包含 stream=True
        for params in call_params:
            assert params.get("stream") is True, f"stream 参数在调用中丢失: {params}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
