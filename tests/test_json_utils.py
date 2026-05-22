"""test_json_utils — JSON 清洗与提取工具测试。"""

import pytest
from data_value_common.core.json_utils import (
    extract_json_object,
    strip_markdown_fence,
    strip_think_tags,
)
from data_value_common.core.errors import CommonError


class TestStripThinkTags:
    def test_removes_think_block(self):
        text = "前文<think>这是思考内容</think>后文"
        assert strip_think_tags(text) == "前文后文"

    def test_removes_multiline_think(self):
        text = "<think>\n第一行\n第二行\n</think>结果"
        assert strip_think_tags(text) == "结果"

    def test_removes_multiple_think_blocks(self):
        text = "<think>a</think>中间<think>b</think>结尾"
        assert strip_think_tags(text) == "中间结尾"

    def test_no_think_tags(self):
        text = '{"key": "value"}'
        assert strip_think_tags(text) == text

    def test_empty_string(self):
        assert strip_think_tags("") == ""


class TestStripMarkdownFence:
    def test_removes_json_fence(self):
        text = '```json\n{"key": "value"}\n```'
        assert strip_markdown_fence(text) == '{"key": "value"}'

    def test_removes_plain_fence(self):
        text = '```\n{"key": "value"}\n```'
        assert strip_markdown_fence(text) == '{"key": "value"}'

    def test_no_fence(self):
        text = '{"key": "value"}'
        assert strip_markdown_fence(text) == text

    def test_fence_with_leading_spaces(self):
        text = '  ```json\n{"a": 1}\n```'
        assert '"a"' in strip_markdown_fence(text)


class TestExtractJsonObject:
    def test_plain_json(self):
        result = extract_json_object('{"name": "test", "value": 42}')
        assert result == {"name": "test", "value": 42}

    def test_with_think_tags(self):
        text = '<think>思考中...</think>{"result": true}'
        result = extract_json_object(text)
        assert result == {"result": True}

    def test_with_markdown_fence(self):
        text = '```json\n{"result": true}\n```'
        result = extract_json_object(text)
        assert result == {"result": True}

    def test_with_surrounding_text(self):
        text = '这是前缀文本 {"key": "value"} 这是后缀文本'
        result = extract_json_object(text)
        assert result == {"key": "value"}

    def test_with_think_and_fence(self):
        text = '<think>思考</think>\n```json\n{"a": 1}\n```'
        result = extract_json_object(text)
        assert result == {"a": 1}

    def test_no_json_raises(self):
        with pytest.raises(CommonError) as exc_info:
            extract_json_object("这里没有 JSON")
        assert exc_info.value.code == "JSON_PARSE_ERROR"

    def test_truncated_json_raises(self):
        with pytest.raises(CommonError) as exc_info:
            extract_json_object('{"key": "value", "incomplete":')
        assert exc_info.value.code == "JSON_PARSE_ERROR"

    def test_empty_string_raises(self):
        with pytest.raises(CommonError):
            extract_json_object("")

    def test_nested_json(self):
        text = '{"outer": {"inner": [1, 2, 3]}}'
        result = extract_json_object(text)
        assert result["outer"]["inner"] == [1, 2, 3]
