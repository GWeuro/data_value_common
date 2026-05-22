"""test_fields — 字段解析与标准化测试。"""

import pytest
from data_value_common.components.fields import (
    FieldInfo,
    normalize_field_name,
    parse_raw_fields,
)
from data_value_common.core.errors import CommonError


class TestParseRawFields:
    def test_comma_separated(self):
        fields = parse_raw_fields("客户编号, 订单时间, 订单金额")
        assert len(fields) == 3
        assert fields[0].name == "客户编号"
        assert fields[1].name == "订单时间"
        assert fields[2].name == "订单金额"

    def test_semicolon_separated(self):
        fields = parse_raw_fields("字段A; 字段B; 字段C")
        assert len(fields) == 3

    def test_chinese_comma(self):
        fields = parse_raw_fields("字段A，字段B，字段C")
        assert len(fields) == 3

    def test_chinese_semicolon(self):
        fields = parse_raw_fields("字段A；字段B；字段C")
        assert len(fields) == 3

    def test_newline_separated(self):
        fields = parse_raw_fields("字段A\n字段B\n字段C")
        assert len(fields) == 3

    def test_chinese_pause_mark(self):
        fields = parse_raw_fields("字段A、字段B、字段C")
        assert len(fields) == 3

    def test_mixed_separators(self):
        fields = parse_raw_fields("A, B; C，D\nE")
        assert len(fields) == 5

    def test_deduplication(self):
        fields = parse_raw_fields("A, B, A, C, B")
        assert len(fields) == 3
        names = [f.name for f in fields]
        assert names == ["A", "B", "C"]

    def test_strips_whitespace(self):
        fields = parse_raw_fields("  字段A  ,  字段B  ")
        assert fields[0].name == "字段A"
        assert fields[1].name == "字段B"

    def test_empty_raises(self):
        with pytest.raises(CommonError) as exc_info:
            parse_raw_fields("")
        assert exc_info.value.code == "FIELD_INPUT_EMPTY"

    def test_whitespace_only_raises(self):
        with pytest.raises(CommonError) as exc_info:
            parse_raw_fields("   \n\t  ")
        assert exc_info.value.code == "FIELD_INPUT_EMPTY"

    def test_single_field(self):
        fields = parse_raw_fields("唯一字段")
        assert len(fields) == 1
        assert fields[0].name == "唯一字段"

    def test_field_info_defaults(self):
        fields = parse_raw_fields("字段A")
        assert fields[0].aliases == []
        assert fields[0].data_type == ""
        assert fields[0].sample_values == []


class TestNormalizeFieldName:
    def test_strips_whitespace(self):
        assert normalize_field_name("  hello  ") == "hello"

    def test_replaces_spaces_with_underscore(self):
        assert normalize_field_name("first name") == "first_name"

    def test_multiple_spaces(self):
        assert normalize_field_name("a   b   c") == "a_b_c"

    def test_tabs(self):
        assert normalize_field_name("a\tb") == "a_b"
