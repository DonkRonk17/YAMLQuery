#!/usr/bin/env python3
"""
YAMLQuery v1.0.0 - Comprehensive Test Suite
============================================

Tests: Unit, Integration, Edge Cases
Target: 100% pass rate
Builder: ATLAS | Team Brain | Metaphy LLC
"""

import os
import sys
import json
import math
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch
from io import StringIO

sys.path.insert(0, os.path.dirname(__file__))
from yamlquery import (
    YAMLParser,
    YAMLPathEvaluator,
    YAMLFilter,
    YAMLSearcher,
    YAMLStats,
    YAMLFormatter,
    ParseError,
    PathError,
    FilterError,
    InputError,
    YAMLQueryError,
    load_yaml,
    get_document,
    main,
    set_color,
    VERSION,
    TOOL_NAME,
    EXIT_SUCCESS,
    EXIT_NO_MATCH,
    EXIT_ERROR,
)


# ---------------------------------------------------------------------------
# Test Utilities
# ---------------------------------------------------------------------------
def make_temp_yaml(content):
    """Create a temporary YAML file and return its path."""
    fd, path = tempfile.mkstemp(suffix=".yaml")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content))
    return path


# ---------------------------------------------------------------------------
# Unit Tests: YAML Parser
# ---------------------------------------------------------------------------
class TestYAMLParserBasic(unittest.TestCase):
    """Test basic YAML parsing functionality."""

    def test_parse_simple_mapping(self):
        text = "name: Alice\nage: 30"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0], {"name": "Alice", "age": 30})

    def test_parse_nested_mapping(self):
        text = "person:\n  name: Bob\n  age: 25"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0], {"person": {"name": "Bob", "age": 25}})

    def test_parse_simple_sequence(self):
        text = "- apple\n- banana\n- cherry"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0], ["apple", "banana", "cherry"])

    def test_parse_mapping_with_sequence(self):
        text = "fruits:\n  - apple\n  - banana"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0], {"fruits": ["apple", "banana"]})

    def test_parse_sequence_of_mappings(self):
        text = "- name: Alice\n  age: 30\n- name: Bob\n  age: 25"
        docs = YAMLParser.parse(text)
        expected = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
        self.assertEqual(docs[0], expected)

    def test_parse_empty_input(self):
        docs = YAMLParser.parse("")
        self.assertEqual(docs, [None])

    def test_parse_null_input(self):
        docs = YAMLParser.parse(None)
        self.assertEqual(docs, [None])

    def test_parse_whitespace_only(self):
        docs = YAMLParser.parse("   \n\n  ")
        self.assertEqual(docs, [None])

    def test_parse_comment_only(self):
        docs = YAMLParser.parse("# Just a comment\n# Another comment")
        self.assertEqual(docs, [None])


class TestYAMLParserTypes(unittest.TestCase):
    """Test YAML type inference."""

    def test_null_values(self):
        for text in ["val: null", "val: ~", "val:"]:
            docs = YAMLParser.parse(text)
            self.assertIsNone(docs[0]["val"], "Failed for: {}".format(text))

    def test_boolean_true(self):
        for val in ["true", "True", "TRUE", "yes", "Yes", "on", "On"]:
            docs = YAMLParser.parse("val: {}".format(val))
            self.assertTrue(docs[0]["val"], "Failed for: {}".format(val))

    def test_boolean_false(self):
        for val in ["false", "False", "FALSE", "no", "No", "off", "Off"]:
            docs = YAMLParser.parse("val: {}".format(val))
            self.assertFalse(docs[0]["val"], "Failed for: {}".format(val))

    def test_integer(self):
        docs = YAMLParser.parse("val: 42")
        self.assertEqual(docs[0]["val"], 42)
        self.assertIsInstance(docs[0]["val"], int)

    def test_negative_integer(self):
        docs = YAMLParser.parse("val: -17")
        self.assertEqual(docs[0]["val"], -17)

    def test_hex_integer(self):
        docs = YAMLParser.parse("val: 0xFF")
        self.assertEqual(docs[0]["val"], 255)

    def test_octal_integer(self):
        docs = YAMLParser.parse("val: 0o17")
        self.assertEqual(docs[0]["val"], 15)

    def test_float(self):
        docs = YAMLParser.parse("val: 3.14")
        self.assertAlmostEqual(docs[0]["val"], 3.14)

    def test_scientific_notation(self):
        docs = YAMLParser.parse("val: 1.5e10")
        self.assertAlmostEqual(docs[0]["val"], 1.5e10)

    def test_infinity(self):
        docs = YAMLParser.parse("val: .inf")
        self.assertEqual(docs[0]["val"], float("inf"))

    def test_negative_infinity(self):
        docs = YAMLParser.parse("val: -.inf")
        self.assertEqual(docs[0]["val"], float("-inf"))

    def test_nan(self):
        docs = YAMLParser.parse("val: .nan")
        self.assertTrue(math.isnan(docs[0]["val"]))

    def test_quoted_string(self):
        docs = YAMLParser.parse('val: "hello world"')
        self.assertEqual(docs[0]["val"], "hello world")

    def test_single_quoted_string(self):
        docs = YAMLParser.parse("val: 'hello world'")
        self.assertEqual(docs[0]["val"], "hello world")

    def test_string_preserved(self):
        docs = YAMLParser.parse("val: just a string")
        self.assertEqual(docs[0]["val"], "just a string")

    def test_quoted_number_stays_string(self):
        docs = YAMLParser.parse('val: "42"')
        self.assertEqual(docs[0]["val"], "42")
        self.assertIsInstance(docs[0]["val"], str)


class TestYAMLParserMultiDocument(unittest.TestCase):
    """Test multi-document YAML parsing."""

    def test_two_documents(self):
        text = "name: doc1\n---\nname: doc2"
        docs = YAMLParser.parse(text)
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["name"], "doc1")
        self.assertEqual(docs[1]["name"], "doc2")

    def test_three_documents(self):
        text = "a: 1\n---\nb: 2\n---\nc: 3"
        docs = YAMLParser.parse(text)
        self.assertEqual(len(docs), 3)

    def test_document_end_marker(self):
        text = "name: doc1\n...\nname: doc2"
        docs = YAMLParser.parse(text)
        self.assertEqual(len(docs), 2)

    def test_leading_document_separator(self):
        text = "---\nname: doc1\n---\nname: doc2"
        docs = YAMLParser.parse(text)
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["name"], "doc1")
        self.assertEqual(docs[1]["name"], "doc2")


class TestYAMLParserFlowCollections(unittest.TestCase):
    """Test flow collection (inline) parsing."""

    def test_flow_mapping(self):
        text = "val: {a: 1, b: 2}"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["val"], {"a": 1, "b": 2})

    def test_flow_sequence(self):
        text = "val: [1, 2, 3]"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["val"], [1, 2, 3])

    def test_flow_nested(self):
        text = "val: {a: [1, 2], b: {c: 3}}"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["val"]["a"], [1, 2])
        self.assertEqual(docs[0]["val"]["b"], {"c": 3})

    def test_flow_empty_mapping(self):
        text = "val: {}"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["val"], {})

    def test_flow_empty_sequence(self):
        text = "val: []"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["val"], [])


class TestYAMLParserQuoting(unittest.TestCase):
    """Test quoted string handling."""

    def test_double_quote_escape(self):
        docs = YAMLParser.parse('val: "line1\\nline2"')
        self.assertIn("\n", docs[0]["val"])

    def test_double_quote_tab(self):
        docs = YAMLParser.parse('val: "col1\\tcol2"')
        self.assertIn("\t", docs[0]["val"])

    def test_colon_in_value(self):
        docs = YAMLParser.parse("url: http://example.com")
        self.assertEqual(docs[0]["url"], "http://example.com")

    def test_hash_in_quoted_string(self):
        docs = YAMLParser.parse('val: "has # hash"')
        self.assertEqual(docs[0]["val"], "has # hash")


class TestYAMLParserComments(unittest.TestCase):
    """Test comment handling."""

    def test_inline_comment(self):
        docs = YAMLParser.parse("name: Alice # the admin")
        self.assertEqual(docs[0]["name"], "Alice")

    def test_full_line_comment(self):
        text = "# This is a comment\nname: Alice"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["name"], "Alice")

    def test_comment_between_keys(self):
        text = "a: 1\n# comment\nb: 2"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0], {"a": 1, "b": 2})


class TestYAMLParserAnchors(unittest.TestCase):
    """Test anchor and alias support."""

    def test_basic_anchor_alias(self):
        text = "defaults: &defaults\n  color: blue\n  size: medium\nitem:\n  <<: *defaults\n  name: widget"
        docs = YAMLParser.parse(text)
        self.assertIsNotNone(docs[0])

    def test_value_anchor(self):
        text = "color: &main blue\nbackground: *main"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["background"], "blue")


class TestYAMLParserSerializer(unittest.TestCase):
    """Test YAML serialization."""

    def test_serialize_dict(self):
        result = YAMLParser.serialize({"a": 1, "b": "hello"})
        self.assertIn("a:", result)
        self.assertIn("b:", result)

    def test_serialize_list(self):
        result = YAMLParser.serialize([1, 2, 3])
        self.assertIn("- 1", result)
        self.assertIn("- 2", result)

    def test_serialize_null(self):
        self.assertEqual(YAMLParser.serialize(None), "null")

    def test_serialize_bool(self):
        self.assertEqual(YAMLParser.serialize(True), "true")
        self.assertEqual(YAMLParser.serialize(False), "false")

    def test_serialize_nested(self):
        data = {"person": {"name": "Alice", "hobbies": ["reading", "coding"]}}
        result = YAMLParser.serialize(data)
        self.assertIn("person:", result)
        self.assertIn("name:", result)
        self.assertIn("- reading", result)

    def test_serialize_special_string(self):
        result = YAMLParser.serialize("true")
        self.assertIn('"true"', result)

    def test_serialize_empty_string(self):
        result = YAMLParser.serialize("")
        self.assertEqual(result, '""')

    def test_serialize_infinity(self):
        self.assertEqual(YAMLParser.serialize(float("inf")), ".inf")

    def test_serialize_neg_infinity(self):
        self.assertEqual(YAMLParser.serialize(float("-inf")), "-.inf")

    def test_serialize_nan(self):
        self.assertEqual(YAMLParser.serialize(float("nan")), ".nan")


# ---------------------------------------------------------------------------
# Unit Tests: Path Evaluator
# ---------------------------------------------------------------------------
class TestYAMLPathEvaluator(unittest.TestCase):
    """Test path evaluation on parsed YAML data."""

    def setUp(self):
        self.data = {
            "services": {
                "web": {
                    "image": "nginx",
                    "ports": [80, 443],
                    "env": {"DEBUG": True},
                },
                "api": {
                    "image": "node",
                    "ports": [3000],
                },
            },
            "version": "3.8",
        }

    def test_simple_key(self):
        self.assertEqual(YAMLPathEvaluator.evaluate(self.data, "version"), "3.8")

    def test_nested_key(self):
        self.assertEqual(YAMLPathEvaluator.evaluate(self.data, "services.web.image"), "nginx")

    def test_deep_nested(self):
        self.assertTrue(YAMLPathEvaluator.evaluate(self.data, "services.web.env.DEBUG"))

    def test_array_index(self):
        self.assertEqual(YAMLPathEvaluator.evaluate(self.data, "services.web.ports[0]"), 80)

    def test_array_last(self):
        self.assertEqual(YAMLPathEvaluator.evaluate(self.data, "services.web.ports[-1]"), 443)

    def test_wildcard(self):
        result = YAMLPathEvaluator.evaluate(self.data, "services.web.ports[*]")
        self.assertEqual(result, [80, 443])

    def test_root_path(self):
        result = YAMLPathEvaluator.evaluate(self.data, "$")
        self.assertEqual(result, self.data)

    def test_empty_path(self):
        result = YAMLPathEvaluator.evaluate(self.data, "")
        self.assertEqual(result, self.data)

    def test_missing_key(self):
        with self.assertRaises(PathError):
            YAMLPathEvaluator.evaluate(self.data, "nonexistent")

    def test_index_out_of_range(self):
        with self.assertRaises(PathError):
            YAMLPathEvaluator.evaluate(self.data, "services.web.ports[99]")

    def test_wildcard_on_non_list(self):
        with self.assertRaises(PathError):
            YAMLPathEvaluator.evaluate(self.data, "services[*]")

    def test_index_on_non_list(self):
        with self.assertRaises(PathError):
            YAMLPathEvaluator.evaluate(self.data, "version[0]")

    def test_key_on_scalar(self):
        with self.assertRaises(PathError):
            YAMLPathEvaluator.evaluate(self.data, "version.sub")


# ---------------------------------------------------------------------------
# Unit Tests: Filter
# ---------------------------------------------------------------------------
class TestYAMLFilter(unittest.TestCase):
    """Test sequence filtering."""

    def setUp(self):
        self.users = [
            {"name": "Alice", "age": 30, "role": "admin"},
            {"name": "Bob", "age": 25, "role": "user"},
            {"name": "Charlie", "age": 35, "role": "admin"},
            {"name": "Diana", "age": 28, "role": "user"},
        ]

    def test_equals(self):
        result = YAMLFilter.filter(self.users, ["role=admin"])
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["name"], "Alice")

    def test_not_equals(self):
        result = YAMLFilter.filter(self.users, ["role!=admin"])
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["name"], "Bob")

    def test_greater_than(self):
        result = YAMLFilter.filter(self.users, ["age>30"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Charlie")

    def test_less_than(self):
        result = YAMLFilter.filter(self.users, ["age<28"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Bob")

    def test_greater_equal(self):
        result = YAMLFilter.filter(self.users, ["age>=30"])
        self.assertEqual(len(result), 2)

    def test_less_equal(self):
        result = YAMLFilter.filter(self.users, ["age<=28"])
        self.assertEqual(len(result), 2)

    def test_contains(self):
        result = YAMLFilter.filter(self.users, ["name~li"])
        self.assertEqual(len(result), 2)

    def test_starts_with(self):
        result = YAMLFilter.filter(self.users, ["name^A"])
        self.assertEqual(len(result), 1)

    def test_ends_with(self):
        result = YAMLFilter.filter(self.users, ["name$e"])
        self.assertEqual(len(result), 2)

    def test_multiple_conditions_and(self):
        result = YAMLFilter.filter(self.users, ["role=admin", "age>30"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Charlie")

    def test_no_matches(self):
        result = YAMLFilter.filter(self.users, ["role=superadmin"])
        self.assertEqual(len(result), 0)

    def test_invalid_condition(self):
        with self.assertRaises(FilterError):
            YAMLFilter.filter(self.users, ["invalid"])

    def test_filter_non_list(self):
        with self.assertRaises(FilterError):
            YAMLFilter.filter({"a": 1}, ["a=1"])

    def test_filter_missing_field(self):
        result = YAMLFilter.filter(self.users, ["nonexistent=x"])
        self.assertEqual(len(result), 0)


# ---------------------------------------------------------------------------
# Unit Tests: Searcher
# ---------------------------------------------------------------------------
class TestYAMLSearcher(unittest.TestCase):
    """Test recursive search."""

    def setUp(self):
        self.data = {
            "database": {
                "host": "localhost",
                "port": 5432,
                "name": "mydb",
            },
            "server": {
                "host": "0.0.0.0",
                "port": 8080,
            },
        }

    def test_search_key(self):
        results = YAMLSearcher.search(self.data, "host")
        key_matches = [r for r in results if r["match"] == "key"]
        self.assertEqual(len(key_matches), 2)

    def test_search_value(self):
        results = YAMLSearcher.search(self.data, "localhost")
        value_matches = [r for r in results if r["match"] == "value"]
        self.assertEqual(len(value_matches), 1)

    def test_search_number(self):
        results = YAMLSearcher.search(self.data, "5432")
        self.assertTrue(len(results) >= 1)

    def test_search_case_insensitive(self):
        results = YAMLSearcher.search(self.data, "HOST", case_sensitive=False)
        self.assertTrue(len(results) >= 2)

    def test_search_case_sensitive(self):
        results = YAMLSearcher.search(self.data, "HOST", case_sensitive=True)
        self.assertEqual(len(results), 0)

    def test_search_no_match(self):
        results = YAMLSearcher.search(self.data, "zzz_nonexistent")
        self.assertEqual(len(results), 0)

    def test_search_in_list(self):
        data = {"items": ["apple", "banana", "cherry"]}
        results = YAMLSearcher.search(data, "banana")
        self.assertTrue(len(results) >= 1)

    def test_search_regex(self):
        results = YAMLSearcher.search(self.data, r"port")
        self.assertTrue(len(results) >= 2)

    def test_search_path_format(self):
        results = YAMLSearcher.search(self.data, "host")
        paths = [r["path"] for r in results]
        self.assertTrue(any("database" in p for p in paths))
        self.assertTrue(any("server" in p for p in paths))


# ---------------------------------------------------------------------------
# Unit Tests: Stats
# ---------------------------------------------------------------------------
class TestYAMLStats(unittest.TestCase):
    """Test numeric statistics."""

    def test_basic_stats(self):
        data = [1, 2, 3, 4, 5]
        result = YAMLStats.stats(data)
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["sum"], 15)
        self.assertEqual(result["min"], 1.0)
        self.assertEqual(result["max"], 5.0)
        self.assertEqual(result["mean"], 3.0)
        self.assertEqual(result["median"], 3.0)

    def test_single_value(self):
        result = YAMLStats.stats([42])
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["mean"], 42.0)
        self.assertEqual(result["stdev"], 0.0)

    def test_nested_numbers(self):
        data = {"a": 10, "b": {"c": 20}, "d": [30, 40]}
        result = YAMLStats.stats(data)
        self.assertEqual(result["count"], 4)
        self.assertEqual(result["sum"], 100)

    def test_no_numbers(self):
        result = YAMLStats.stats({"a": "hello", "b": "world"})
        self.assertIsNone(result)

    def test_stats_with_path(self):
        data = {"scores": [85, 90, 95, 100]}
        result = YAMLStats.stats(data, "scores")
        self.assertEqual(result["count"], 4)
        self.assertEqual(result["min"], 85.0)

    def test_percentiles(self):
        data = list(range(1, 101))
        result = YAMLStats.stats(data)
        self.assertAlmostEqual(result["p25"], 25.75, places=1)
        self.assertAlmostEqual(result["p75"], 75.25, places=1)

    def test_even_count_median(self):
        result = YAMLStats.stats([1, 2, 3, 4])
        self.assertEqual(result["median"], 2.5)

    def test_ignores_booleans(self):
        data = [1, True, 2, False, 3]
        result = YAMLStats.stats(data)
        self.assertEqual(result["count"], 3)

    def test_ignores_inf_nan(self):
        data = [1, float("inf"), 2, float("nan"), 3]
        result = YAMLStats.stats(data)
        self.assertEqual(result["count"], 3)


# ---------------------------------------------------------------------------
# Unit Tests: Formatter
# ---------------------------------------------------------------------------
class TestYAMLFormatter(unittest.TestCase):
    """Test output formatting."""

    def setUp(self):
        set_color(False)

    def test_format_yaml(self):
        result = YAMLFormatter.format({"name": "test"}, "yaml")
        self.assertIn("name:", result)

    def test_format_json(self):
        result = YAMLFormatter.format({"name": "test"}, "json")
        parsed = json.loads(result)
        self.assertEqual(parsed["name"], "test")

    def test_format_plain_string(self):
        result = YAMLFormatter.format("hello", "plain")
        self.assertEqual(result, "hello")

    def test_format_plain_list(self):
        result = YAMLFormatter.format([1, 2, 3], "plain")
        self.assertEqual(result, "1\n2\n3")

    def test_format_plain_dict(self):
        result = YAMLFormatter.format({"a": 1}, "plain")
        self.assertEqual(result, "a: 1")

    def test_format_count_list(self):
        result = YAMLFormatter.format([1, 2, 3], "count")
        self.assertEqual(result, "3")

    def test_format_count_dict(self):
        result = YAMLFormatter.format({"a": 1, "b": 2}, "count")
        self.assertEqual(result, "2")

    def test_format_count_scalar(self):
        result = YAMLFormatter.format(42, "count")
        self.assertEqual(result, "1")

    def test_format_count_none(self):
        result = YAMLFormatter.format(None, "count")
        self.assertEqual(result, "0")

    def test_format_table(self):
        data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
        result = YAMLFormatter.format(data, "table")
        self.assertIn("Alice", result)
        self.assertIn("Bob", result)

    def test_format_unknown(self):
        with self.assertRaises(YAMLQueryError):
            YAMLFormatter.format({}, "xml")


# ---------------------------------------------------------------------------
# Unit Tests: File Loading
# ---------------------------------------------------------------------------
class TestFileLoading(unittest.TestCase):
    """Test file loading."""

    def test_load_yaml_file(self):
        path = make_temp_yaml("name: test\nvalue: 42")
        try:
            text = load_yaml(path)
            self.assertIn("name:", text)
        finally:
            os.unlink(path)

    def test_load_missing_file(self):
        with self.assertRaises(InputError):
            load_yaml("/nonexistent/path/file.yaml")

    def test_load_directory(self):
        with self.assertRaises(InputError):
            load_yaml(tempfile.gettempdir())


class TestGetDocument(unittest.TestCase):
    """Test document selection."""

    def test_get_first_doc(self):
        docs = [{"a": 1}, {"b": 2}]
        self.assertEqual(get_document(docs, 0), {"a": 1})

    def test_get_second_doc(self):
        docs = [{"a": 1}, {"b": 2}]
        self.assertEqual(get_document(docs, 1), {"b": 2})

    def test_get_default_doc(self):
        docs = [{"a": 1}, {"b": 2}]
        self.assertEqual(get_document(docs, None), {"a": 1})

    def test_get_out_of_range(self):
        docs = [{"a": 1}]
        with self.assertRaises(InputError):
            get_document(docs, 5)


# ---------------------------------------------------------------------------
# Integration Tests: CLI Commands
# ---------------------------------------------------------------------------
class TestCLIGet(unittest.TestCase):
    """Integration test: get command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("""\
            name: TestApp
            version: "2.1.0"
            settings:
              debug: true
              port: 8080
              tags:
                - alpha
                - beta
        """)

    def tearDown(self):
        os.unlink(self.path)

    def test_get_simple_key(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["get", self.path, "name", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn("TestApp", out.getvalue())

    def test_get_nested(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["get", self.path, "settings.port", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn("8080", out.getvalue())

    def test_get_array_item(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["get", self.path, "settings.tags[0]", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn("alpha", out.getvalue())

    def test_get_json_format(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["get", self.path, "settings", "--no-color", "-f", "json"])
        self.assertEqual(code, EXIT_SUCCESS)
        result = json.loads(out.getvalue())
        self.assertEqual(result["port"], 8080)

    def test_get_missing_path(self):
        code = main(["get", self.path, "nonexistent", "--no-color"])
        self.assertEqual(code, EXIT_ERROR)


class TestCLIFilter(unittest.TestCase):
    """Integration test: filter command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("""\
            users:
              - name: Alice
                age: 30
                role: admin
              - name: Bob
                age: 25
                role: user
              - name: Charlie
                age: 35
                role: admin
        """)

    def tearDown(self):
        os.unlink(self.path)

    def test_filter_equals(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["filter", self.path, "role=admin", "--path", "users", "--no-color", "-f", "json"])
        self.assertEqual(code, EXIT_SUCCESS)
        result = json.loads(out.getvalue())
        self.assertEqual(len(result), 2)

    def test_filter_greater_than(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["filter", self.path, "age>30", "--path", "users", "--no-color", "-f", "json"])
        self.assertEqual(code, EXIT_SUCCESS)
        result = json.loads(out.getvalue())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Charlie")

    def test_filter_no_match(self):
        code = main(["filter", self.path, "role=superadmin", "--path", "users", "--no-color"])
        self.assertEqual(code, EXIT_NO_MATCH)


class TestCLISearch(unittest.TestCase):
    """Integration test: search command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("""\
            database:
              host: localhost
              port: 5432
            server:
              host: 0.0.0.0
              port: 8080
        """)

    def tearDown(self):
        os.unlink(self.path)

    def test_search_match(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["search", self.path, "host", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn("host", out.getvalue())

    def test_search_no_match(self):
        code = main(["search", self.path, "zzz_nonexistent", "--no-color"])
        self.assertEqual(code, EXIT_NO_MATCH)


class TestCLIKeys(unittest.TestCase):
    """Integration test: keys command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("""\
            name: test
            version: "1.0"
            settings:
              debug: true
              port: 8080
        """)

    def tearDown(self):
        os.unlink(self.path)

    def test_root_keys(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["keys", self.path, "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        output = out.getvalue()
        self.assertIn("name", output)
        self.assertIn("version", output)
        self.assertIn("settings", output)

    def test_nested_keys(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["keys", self.path, "settings", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        output = out.getvalue()
        self.assertIn("debug", output)
        self.assertIn("port", output)


class TestCLIStats(unittest.TestCase):
    """Integration test: stats command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("""\
            scores:
              - 85
              - 90
              - 95
              - 100
        """)

    def tearDown(self):
        os.unlink(self.path)

    def test_stats_output(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["stats", self.path, "scores", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        output = out.getvalue()
        self.assertIn("count", output)
        self.assertIn("mean", output)


class TestCLIPretty(unittest.TestCase):
    """Integration test: pretty command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("name: test\nvalue: 42")

    def tearDown(self):
        os.unlink(self.path)

    def test_pretty_output(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["pretty", self.path, "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn("name:", out.getvalue())


class TestCLIValidate(unittest.TestCase):
    """Integration test: validate command."""

    def setUp(self):
        set_color(False)

    def test_valid_yaml(self):
        path = make_temp_yaml("name: test\nvalue: 42")
        try:
            with patch("sys.stdout", new_callable=StringIO) as out:
                code = main(["validate", path, "--no-color"])
            self.assertEqual(code, EXIT_SUCCESS)
            self.assertIn("[OK]", out.getvalue())
        finally:
            os.unlink(path)


class TestCLIJson(unittest.TestCase):
    """Integration test: json command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("name: test\nvalue: 42")

    def tearDown(self):
        os.unlink(self.path)

    def test_json_output(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["json", self.path, "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        result = json.loads(out.getvalue())
        self.assertEqual(result["name"], "test")
        self.assertEqual(result["value"], 42)


class TestCLICount(unittest.TestCase):
    """Integration test: count command."""

    def setUp(self):
        set_color(False)
        self.path = make_temp_yaml("items:\n  - a\n  - b\n  - c")

    def tearDown(self):
        os.unlink(self.path)

    def test_count_list(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["count", self.path, "items", "--no-color"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertEqual(out.getvalue().strip(), "3")


class TestCLIVersion(unittest.TestCase):
    """Integration test: version command."""

    def test_version_output(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            code = main(["version"])
        self.assertEqual(code, EXIT_SUCCESS)
        self.assertIn(VERSION, out.getvalue())
        self.assertIn(TOOL_NAME, out.getvalue())


class TestCLINoCommand(unittest.TestCase):
    """Integration test: no command."""

    def test_no_command_shows_help(self):
        code = main([])
        self.assertEqual(code, EXIT_ERROR)


# ---------------------------------------------------------------------------
# Edge Case Tests
# ---------------------------------------------------------------------------
class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error handling."""

    def setUp(self):
        set_color(False)

    def test_deeply_nested(self):
        text = "a:\n  b:\n    c:\n      d:\n        e: deep"
        docs = YAMLParser.parse(text)
        result = YAMLPathEvaluator.evaluate(docs[0], "a.b.c.d.e")
        self.assertEqual(result, "deep")

    def test_unicode_values(self):
        text = 'name: "Hello World"\nlang: English'
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["name"], "Hello World")

    def test_large_list(self):
        items = "\n".join("- item_{}".format(i) for i in range(100))
        docs = YAMLParser.parse(items)
        self.assertEqual(len(docs[0]), 100)

    def test_empty_mapping_values(self):
        text = "a:\nb:\nc:"
        docs = YAMLParser.parse(text)
        self.assertIsNone(docs[0]["a"])
        self.assertIsNone(docs[0]["b"])
        self.assertIsNone(docs[0]["c"])

    def test_mixed_types_in_list(self):
        text = "- 1\n- hello\n- true\n- null\n- 3.14"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0][0], 1)
        self.assertEqual(docs[0][1], "hello")
        self.assertTrue(docs[0][2])
        self.assertIsNone(docs[0][3])
        self.assertAlmostEqual(docs[0][4], 3.14)

    def test_format_table_non_dict_list(self):
        result = YAMLFormatter.format([1, 2, 3], "table")
        self.assertEqual(result, "1\n2\n3")

    def test_filter_with_contains_op(self):
        data = [{"name": "hello world"}, {"name": "goodbye"}]
        result = YAMLFilter.filter(data, ["name~hello"])
        self.assertEqual(len(result), 1)

    def test_stats_empty_list(self):
        result = YAMLStats.stats([])
        self.assertIsNone(result)

    def test_roundtrip_simple(self):
        original = {"name": "Alice", "age": 30, "active": True}
        serialized = YAMLParser.serialize(original)
        reparsed = YAMLParser.parse(serialized)[0]
        self.assertEqual(reparsed["name"], "Alice")
        self.assertEqual(reparsed["age"], 30)
        self.assertTrue(reparsed["active"])

    def test_colon_in_value(self):
        text = "url: http://example.com:8080/path"
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["url"], "http://example.com:8080/path")

    def test_special_chars_in_key(self):
        text = '"special-key": value'
        docs = YAMLParser.parse(text)
        self.assertEqual(docs[0]["special-key"], "value")

    def test_stdin_empty(self):
        with patch("sys.stdin", StringIO("")):
            with self.assertRaises(InputError):
                load_yaml("-")


class TestRealWorldYAML(unittest.TestCase):
    """Test with real-world YAML patterns."""

    def test_docker_compose(self):
        text = textwrap.dedent("""\
            version: "3.8"
            services:
              web:
                image: nginx:alpine
                ports:
                  - "80:80"
                environment:
                  NODE_ENV: production
        """)
        docs = YAMLParser.parse(text)
        d = docs[0]
        self.assertEqual(d["version"], "3.8")
        self.assertEqual(d["services"]["web"]["image"], "nginx:alpine")
        self.assertEqual(d["services"]["web"]["ports"], ["80:80"])

    def test_github_actions(self):
        text = textwrap.dedent("""\
            name: CI
            on:
              push:
                branches:
                  - main
            jobs:
              build:
                runs-on: ubuntu-latest
                steps:
                  - uses: actions/checkout@v4
                  - name: Run tests
                    run: pytest
        """)
        docs = YAMLParser.parse(text)
        d = docs[0]
        self.assertEqual(d["name"], "CI")
        self.assertEqual(d["jobs"]["build"]["runs-on"], "ubuntu-latest")
        self.assertEqual(len(d["jobs"]["build"]["steps"]), 2)

    def test_kubernetes_deployment(self):
        text = textwrap.dedent("""\
            apiVersion: apps/v1
            kind: Deployment
            metadata:
              name: my-app
            spec:
              replicas: 3
              template:
                spec:
                  containers:
                    - name: app
                      image: myapp:latest
                      ports:
                        - containerPort: 8080
        """)
        docs = YAMLParser.parse(text)
        d = docs[0]
        self.assertEqual(d["kind"], "Deployment")
        self.assertEqual(d["spec"]["replicas"], 3)
        container = d["spec"]["template"]["spec"]["containers"][0]
        self.assertEqual(container["name"], "app")
        self.assertEqual(container["image"], "myapp:latest")

    def test_ansible_playbook(self):
        text = textwrap.dedent("""\
            - hosts: webservers
              become: true
              tasks:
                - name: Install nginx
                  apt:
                    name: nginx
                    state: present
                - name: Start nginx
                  service:
                    name: nginx
                    state: started
        """)
        docs = YAMLParser.parse(text)
        d = docs[0]
        self.assertEqual(len(d), 1)
        play = d[0]
        self.assertEqual(play["hosts"], "webservers")
        self.assertTrue(play["become"])
        self.assertEqual(len(play["tasks"]), 2)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    unittest.main(verbosity=2)
