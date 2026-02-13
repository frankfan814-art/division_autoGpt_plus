"""Token 计数器单元测试。"""

import pytest

from src.utils.token_counter import get_token_counter, TokenCounter


class TestTokenCounter:
    """Token 计数器测试类。"""

    def test_singleton(self):
        """测试单例模式。"""
        counter1 = get_token_counter()
        counter2 = get_token_counter()
        assert counter1 is counter2

    def test_count_chinese_text(self):
        """测试中文文本计数。"""
        counter = get_token_counter()

        # 简单中文文本
        text = "这是一段测试文本，用于验证 token 计数器的准确性。"
        tokens = counter.count_tokens(text)

        # token 数应该大于 0 且小于字符数
        assert tokens > 0
        assert tokens < len(text)

        # 验证计数方法已初始化
        method = counter.get_method()
        assert method in ["qwen", "tiktoken", "unknown"]

    def test_count_mixed_text(self):
        """测试中英文混合文本计数。"""
        counter = get_token_counter()

        text = "Hello 世界！This is a 测试 text with 混合 content。"
        tokens = counter.count_tokens(text)

        assert tokens > 0
        assert tokens < len(text)

    def test_count_empty_text(self):
        """测试空文本计数。"""
        counter = get_token_counter()

        assert counter.count_tokens("") == 0
        assert counter.count_tokens("   ") == 0  # 仅空格

    def test_count_messages(self):
        """测试消息列表计数。"""
        counter = get_token_counter()

        messages = [
            {"role": "system", "content": "你是一个专业的玄幻小说作家。"},
            {"role": "user", "content": "请帮我生成一个修炼体系的设定。"},
        ]

        tokens = counter.count_messages_tokens(messages)

        # 应该大于各条消息 token 数之和（因为有额外的格式 token）
        direct_sum = sum(counter.count_tokens(msg["content"]) for msg in messages)
        assert tokens >= direct_sum

    def test_cost_estimation_qwen_plus(self):
        """测试 qwen-plus 成本估算。"""
        counter = get_token_counter()

        cost = counter.estimate_cost(
            prompt_tokens=1000,
            completion_tokens=1000,
            model="qwen-plus",
        )

        assert cost["total_cost"] > 0
        assert cost["tier"] == "standard"
        assert cost["input_cost"] > 0
        assert cost["output_cost"] > 0

    def test_cost_estimation_qwen_flash(self):
        """测试 qwen-flash 成本估算。"""
        counter = get_token_counter()

        cost = counter.estimate_cost(
            prompt_tokens=1000,
            completion_tokens=1000,
            model="qwen-flash",
        )

        assert cost["total_cost"] > 0
        assert cost["tier"] == "fast"
        # qwen-flash 应该比 qwen-plus 便宜
        cost_plus = counter.estimate_cost(1000, 1000, "qwen-plus")
        assert cost["total_cost"] < cost_plus["total_cost"]

    def test_cost_estimation_qwen3_max(self):
        """测试 qwen3-max 成本估算。"""
        counter = get_token_counter()

        cost = counter.estimate_cost(
            prompt_tokens=1000,
            completion_tokens=1000,
            model="qwen3-max",
        )

        assert cost["total_cost"] > 0
        assert cost["tier"] == "creative"
        # qwen3-max 应该是最贵的
        cost_plus = counter.estimate_cost(1000, 1000, "qwen-plus")
        assert cost["total_cost"] > cost_plus["total_cost"]

    def test_cost_estimation_unknown_model(self):
        """测试未知模型成本估算（应使用默认）。"""
        counter = get_token_counter()

        cost = counter.estimate_cost(
            prompt_tokens=1000,
            completion_tokens=1000,
            model="unknown-model",
        )

        # 应该回退到 standard 层级
        assert cost["tier"] == "standard"
        assert cost["total_cost"] > 0

    def test_large_text(self):
        """测试大文本计数。"""
        counter = get_token_counter()

        # 约 1000 字的文本
        text = "这是一段测试文本。" * 100
        tokens = counter.count_tokens(text)

        assert tokens > 100  # 至少应该有 100+ tokens
        assert tokens < len(text)

    def test_special_characters(self):
        """测试特殊字符计数。"""
        counter = get_token_counter()

        text = "特殊字符测试：\n\t\r\n🎉🔥《》【】"
        tokens = counter.count_tokens(text)

        # 不应该抛出异常
        assert tokens >= 0

    def test_json_content(self):
        """测试 JSON 内容计数。"""
        counter = get_token_counter()

        json_text = '{"name": "主角", "realm": "金丹期", "skills": ["剑法", "法术"]}'
        tokens = counter.count_tokens(json_text)

        assert tokens > 0
        # JSON 内容通常 token 密度较高
        assert tokens < len(json_text)


class TestTokenCounterFallback:
    """Token 计数器回退机制测试。"""

    def test_method_property(self):
        """测试获取计数方法。"""
        counter = get_token_counter()

        # 第一次访问会初始化 tokenizer
        method = counter.get_method()
        assert method in ["qwen", "tiktoken", "unknown"]

    def test_counter_reusability(self):
        """测试计数器可复用性。"""
        counter = get_token_counter()

        # 多次调用应该使用同一个 tokenizer
        tokens1 = counter.count_tokens("第一次调用")
        tokens2 = counter.count_tokens("第二次调用")

        assert tokens1 > 0
        assert tokens2 > 0
        assert counter.get_method() == counter.get_method()
