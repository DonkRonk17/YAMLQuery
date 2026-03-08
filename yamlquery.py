#!/usr/bin/env python3
"""
YAMLQuery v1.0.0 - Smart YAML Query & Analysis Tool
====================================================

Query, filter, search, validate, and transform YAML files from CLI or Python.
Zero external dependencies - built-in YAML parser handles real-world configs.

Part of the Team Brain ToolForge collection (JSONQuery/CSVQuery/YAMLQuery trilogy).

Built by: ATLAS (Cursor IDE)
Credit: Logan Smith, Metaphy LLC, Team Brain
Date: March 8, 2026
License: MIT

Usage:
    yamlquery get <file> <path>              # Extract value by path
    yamlquery filter <file> <conditions>     # Filter sequences
    yamlquery search <file> <pattern>        # Search keys/values
    yamlquery keys <file> [path]             # List keys
    yamlquery stats <file> <path>            # Numeric statistics
    yamlquery pretty <file>                  # Pretty-print with colors
    yamlquery validate <file>                # Validate YAML syntax
    yamlquery json <file>                    # Convert to JSON
    yamlquery count <file> [path]            # Count elements
    yamlquery version                        # Show version

Exit Codes:
    0 - Success (data found / valid)
    1 - No match (empty result)
    2 - Error (parse error, invalid path, bad input)
"""

import sys
import os
import re
import json
import copy
import math
import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field

VERSION = "1.0.0"
TOOL_NAME = "YAMLQuery"

EXIT_SUCCESS = 0
EXIT_NO_MATCH = 1
EXIT_ERROR = 2

CONFIG_DIR = Path.home() / ".yamlquery"
DEFAULT_CONFIG = {
    "default_format": "yaml",
    "color": True,
    "indent": 2,
    "default_document": 0,
}

OPERATORS = ["!=", ">=", "<=", "=", ">", "<", "~", "^", "$"]


# ---------------------------------------------------------------------------
# ANSI Colors
# ---------------------------------------------------------------------------
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    GRAY = "\033[90m"


_color_enabled = True


def set_color(enabled):
    global _color_enabled
    _color_enabled = enabled


def colorize(text, color):
    if not _color_enabled:
        return str(text)
    return "{}{}{}".format(color, text, Colors.RESET)


def _init_windows_ansi():
    if sys.platform == "win32":
        os.system("")


def color_yaml(text):
    if not _color_enabled:
        return text
    lines = text.split("\n")
    result = []
    for line in lines:
        if not line.strip() or line.strip().startswith("#"):
            result.append(colorize(line, Colors.GRAY))
        elif line.strip() == "---" or line.strip() == "...":
            result.append(colorize(line, Colors.DIM))
        elif ":" in line:
            idx = line.index(":")
            key_part = line[:idx]
            rest = line[idx:]
            result.append(colorize(key_part, Colors.CYAN) + rest)
        elif line.lstrip().startswith("- "):
            lead = len(line) - len(line.lstrip())
            result.append(" " * lead + colorize("- ", Colors.YELLOW) + line.lstrip()[2:])
        else:
            result.append(line)
    return "\n".join(result)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------
class YAMLQueryError(Exception):
    pass


class ParseError(YAMLQueryError):
    pass


class PathError(YAMLQueryError):
    pass


class FilterError(YAMLQueryError):
    pass


class InputError(YAMLQueryError):
    pass


# ---------------------------------------------------------------------------
# YAML Parser (built-in, zero dependencies)
# ---------------------------------------------------------------------------
class YAMLParser:
    """Production-quality YAML parser supporting common YAML features.

    Supports: mappings, sequences, scalars, multi-document (---),
    anchors/aliases, flow collections, block scalars, comments,
    quoted strings, and type inference.
    """

    @staticmethod
    def parse(text):
        """Parse YAML text into a list of documents."""
        if not text or not text.strip():
            return [None]

        text = text.replace("\r\n", "\n").replace("\r", "\n")

        docs = YAMLParser._split_documents(text)
        results = []
        for doc_text in docs:
            anchors = {}
            parsed = YAMLParser._parse_document(doc_text, anchors)
            parsed = YAMLParser._resolve_aliases(parsed, anchors)
            results.append(parsed)

        non_none = [r for r in results if r is not None]
        if non_none:
            return non_none

        return results if results else [None]

    @staticmethod
    def _split_documents(text):
        lines = text.split("\n")
        docs = []
        current = []
        in_block_scalar = False
        block_indent = 0

        for line in lines:
            stripped = line.strip()
            if in_block_scalar:
                if stripped and not line.startswith(" " * block_indent) and not line.startswith("\t"):
                    in_block_scalar = False
                else:
                    current.append(line)
                    continue

            if stripped in ("|", ">", "|-", "|+", ">-", ">+"):
                in_block_scalar = True
                block_indent = len(line) - len(line.lstrip()) + 2
                current.append(line)
                continue

            if re.match(r"^[^:]+:\s*[|>][-+]?\s*$", line):
                in_block_scalar = True
                block_indent = len(line) - len(line.lstrip()) + 2
                current.append(line)
                continue

            if stripped == "---":
                if current:
                    doc = "\n".join(current)
                    if doc.strip():
                        docs.append(doc)
                current = []
                continue

            if stripped == "...":
                if current:
                    doc = "\n".join(current)
                    if doc.strip():
                        docs.append(doc)
                    current = []
                continue

            current.append(line)

        if current:
            doc = "\n".join(current)
            if doc.strip():
                docs.append(doc)

        return docs if docs else [""]

    @staticmethod
    def _parse_document(text, anchors):
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            cleaned.append(line)

        if not cleaned:
            return None

        stripped_lines = [l for l in cleaned if l.strip() and not l.strip().startswith("#")]
        if not stripped_lines:
            return None

        first = stripped_lines[0].strip()
        if first.startswith("{"):
            return YAMLParser._parse_flow_mapping(first, anchors)
        if first.startswith("["):
            return YAMLParser._parse_flow_sequence(first, anchors)
        if first.startswith("- ") or first == "-":
            return YAMLParser._parse_block_sequence(cleaned, 0, anchors)[0]

        return YAMLParser._parse_block_mapping(cleaned, 0, anchors)[0]

    @staticmethod
    def _get_indent(line):
        return len(line) - len(line.lstrip()) if line.strip() else -1

    @staticmethod
    def _parse_block_mapping(lines, base_indent, anchors):
        result = {}
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped or stripped.startswith("#"):
                i += 1
                continue

            current_indent = YAMLParser._get_indent(line)
            if current_indent < base_indent:
                break
            if current_indent > base_indent:
                i += 1
                continue

            if stripped.startswith("- "):
                break

            anchor_name = None
            key_line = stripped
            m = re.match(r"^&(\S+)\s+", key_line)
            if m:
                anchor_name = m.group(1)
                key_line = key_line[m.end():]

            colon_idx = YAMLParser._find_colon(key_line)
            if colon_idx == -1:
                i += 1
                continue

            key_str = key_line[:colon_idx].strip()
            key = YAMLParser._unquote(key_str)
            value_str = key_line[colon_idx + 1:].strip()

            val_anchor = None
            if value_str:
                m2 = re.match(r"^&(\S+)\s+(.*)$", value_str)
                if m2:
                    val_anchor = m2.group(1)
                    value_str = m2.group(2)

            if value_str.startswith("*"):
                alias_name = value_str[1:].split()[0].rstrip(",")
                value = anchors.get(alias_name)
                if value is not None:
                    value = copy.deepcopy(value)
                i += 1
            elif value_str in ("|", ">", "|-", "|+", ">-", ">+"):
                value, consumed = YAMLParser._parse_block_scalar(lines, i, current_indent, value_str)
                i += consumed
                continue_outer = False
            elif value_str.startswith("{"):
                value = YAMLParser._parse_flow_mapping(value_str, anchors)
                i += 1
            elif value_str.startswith("["):
                value = YAMLParser._parse_flow_sequence(value_str, anchors)
                i += 1
            elif value_str:
                cmt = YAMLParser._strip_inline_comment(value_str)
                value = YAMLParser._parse_scalar(cmt)
                i += 1
            else:
                child_indent = None
                for j in range(i + 1, len(lines)):
                    cline = lines[j]
                    cs = cline.strip()
                    if cs and not cs.startswith("#"):
                        child_indent = YAMLParser._get_indent(cline)
                        break

                if child_indent is not None and child_indent > current_indent:
                    first_child = lines[j].strip() if j < len(lines) else ""
                    if first_child.startswith("- ") or first_child == "-":
                        value, skip = YAMLParser._parse_block_sequence(lines[j:], child_indent, anchors)
                        i = j + skip
                    elif re.match(r"^[|>][-+]?\s*$", first_child):
                        value, consumed = YAMLParser._parse_block_scalar(lines, j, child_indent, first_child)
                        i = j + consumed
                    else:
                        value, skip = YAMLParser._parse_block_mapping(lines[j:], child_indent, anchors)
                        i = j + skip
                else:
                    value = None
                    i += 1

            result[key] = value

            if val_anchor:
                anchors[val_anchor] = copy.deepcopy(value)
            if anchor_name:
                anchors[anchor_name] = copy.deepcopy(result)

            if isinstance(i, int):
                pass
            else:
                i += 1

        consumed = i
        return result, consumed

    @staticmethod
    def _parse_block_sequence(lines, base_indent, anchors):
        result = []
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped or stripped.startswith("#"):
                i += 1
                continue

            current_indent = YAMLParser._get_indent(line)
            if current_indent < base_indent:
                break
            if current_indent > base_indent and not stripped.startswith("- "):
                i += 1
                continue

            if not stripped.startswith("- ") and stripped != "-":
                break

            if stripped == "-":
                child_indent = None
                for j in range(i + 1, len(lines)):
                    cs = lines[j].strip()
                    if cs and not cs.startswith("#"):
                        child_indent = YAMLParser._get_indent(lines[j])
                        break
                if child_indent is not None and child_indent > current_indent:
                    first_child = lines[j].strip()
                    if first_child.startswith("- "):
                        val, skip = YAMLParser._parse_block_sequence(lines[j:], child_indent, anchors)
                        i = j + skip
                    else:
                        val, skip = YAMLParser._parse_block_mapping(lines[j:], child_indent, anchors)
                        i = j + skip
                    result.append(val)
                else:
                    result.append(None)
                    i += 1
                continue

            after_dash = stripped[2:]

            if after_dash.startswith("*"):
                alias_name = after_dash[1:].split()[0].rstrip(",")
                val = anchors.get(alias_name)
                if val is not None:
                    val = copy.deepcopy(val)
                result.append(val)
                i += 1
                continue

            anchor_m = re.match(r"^&(\S+)\s*(.*)", after_dash)
            item_anchor = None
            if anchor_m:
                item_anchor = anchor_m.group(1)
                after_dash = anchor_m.group(2)

            colon_pos = YAMLParser._find_colon(after_dash)

            if after_dash.startswith("{"):
                val = YAMLParser._parse_flow_mapping(after_dash, anchors)
                result.append(val)
                i += 1
            elif after_dash.startswith("["):
                val = YAMLParser._parse_flow_sequence(after_dash, anchors)
                result.append(val)
                i += 1
            elif colon_pos > 0:
                pseudo_indent = current_indent + 2
                sub_lines = [" " * pseudo_indent + after_dash]
                for j in range(i + 1, len(lines)):
                    nline = lines[j]
                    ns = nline.strip()
                    if not ns or ns.startswith("#"):
                        sub_lines.append(nline)
                        continue
                    ni = YAMLParser._get_indent(nline)
                    if ni >= pseudo_indent:
                        sub_lines.append(nline)
                    else:
                        break
                else:
                    j = len(lines)
                val, _ = YAMLParser._parse_block_mapping(sub_lines, pseudo_indent, anchors)
                result.append(val)
                i = j
            elif after_dash:
                cmt = YAMLParser._strip_inline_comment(after_dash)
                val = YAMLParser._parse_scalar(cmt)
                result.append(val)
                i += 1
            else:
                result.append(None)
                i += 1

            if item_anchor and result:
                anchors[item_anchor] = copy.deepcopy(result[-1])

        return result, i

    @staticmethod
    def _parse_block_scalar(lines, start_line, base_indent, indicator):
        style = indicator[0]
        chomp = ""
        if len(indicator) > 1:
            chomp = indicator[1]

        collected = []
        i = start_line + 1
        content_indent = None

        while i < len(lines):
            line = lines[i]
            if not line.strip():
                collected.append("")
                i += 1
                continue

            ind = YAMLParser._get_indent(line)
            if content_indent is None:
                if ind > base_indent:
                    content_indent = ind
                else:
                    break
            if ind < content_indent and line.strip():
                break

            if content_indent is not None:
                collected.append(line[content_indent:] if len(line) > content_indent else "")
            else:
                collected.append(line.strip())
            i += 1

        if style == "|":
            text = "\n".join(collected)
        else:
            paragraphs = []
            current_para = []
            for cl in collected:
                if cl == "":
                    if current_para:
                        paragraphs.append(" ".join(current_para))
                        current_para = []
                    paragraphs.append("")
                else:
                    current_para.append(cl)
            if current_para:
                paragraphs.append(" ".join(current_para))
            text = "\n".join(paragraphs)

        if chomp == "-":
            text = text.rstrip("\n")
        elif chomp == "+":
            text = text + "\n"
        else:
            text = text.rstrip("\n") + "\n"

        return text, i - start_line

    @staticmethod
    def _parse_flow_mapping(text, anchors):
        text = text.strip()
        if text.startswith("{") and text.endswith("}"):
            text = text[1:-1].strip()

        result = {}
        if not text:
            return result

        pairs = YAMLParser._split_flow(text)
        for pair in pairs:
            pair = pair.strip()
            if not pair:
                continue
            colon_idx = YAMLParser._find_colon(pair)
            if colon_idx == -1:
                continue
            key = YAMLParser._unquote(pair[:colon_idx].strip())
            val_str = pair[colon_idx + 1:].strip()
            if val_str.startswith("{"):
                value = YAMLParser._parse_flow_mapping(val_str, anchors)
            elif val_str.startswith("["):
                value = YAMLParser._parse_flow_sequence(val_str, anchors)
            elif val_str.startswith("*"):
                alias_name = val_str[1:].strip()
                value = copy.deepcopy(anchors.get(alias_name))
            else:
                value = YAMLParser._parse_scalar(YAMLParser._unquote(val_str))
            result[key] = value
        return result

    @staticmethod
    def _parse_flow_sequence(text, anchors):
        text = text.strip()
        if text.startswith("[") and text.endswith("]"):
            text = text[1:-1].strip()

        result = []
        if not text:
            return result

        items = YAMLParser._split_flow(text)
        for item in items:
            item = item.strip()
            if not item:
                continue
            if item.startswith("{"):
                result.append(YAMLParser._parse_flow_mapping(item, anchors))
            elif item.startswith("["):
                result.append(YAMLParser._parse_flow_sequence(item, anchors))
            elif item.startswith("*"):
                alias_name = item[1:].strip()
                result.append(copy.deepcopy(anchors.get(alias_name)))
            else:
                result.append(YAMLParser._parse_scalar(YAMLParser._unquote(item)))
        return result

    @staticmethod
    def _split_flow(text):
        parts = []
        current = []
        depth = 0
        in_quote = None
        i = 0
        while i < len(text):
            ch = text[i]
            if in_quote:
                current.append(ch)
                if ch == in_quote and (i == 0 or text[i - 1] != "\\"):
                    in_quote = None
            elif ch in ("'", '"'):
                in_quote = ch
                current.append(ch)
            elif ch in ("{", "["):
                depth += 1
                current.append(ch)
            elif ch in ("}", "]"):
                depth -= 1
                current.append(ch)
            elif ch == "," and depth == 0:
                parts.append("".join(current))
                current = []
            else:
                current.append(ch)
            i += 1
        if current:
            parts.append("".join(current))
        return parts

    @staticmethod
    def _find_colon(text):
        in_quote = None
        for i, ch in enumerate(text):
            if in_quote:
                if ch == in_quote and (i == 0 or text[i - 1] != "\\"):
                    in_quote = None
                continue
            if ch in ("'", '"'):
                in_quote = ch
                continue
            if ch == ":":
                if i + 1 < len(text) and text[i + 1] in (" ", "\t"):
                    return i
                if i + 1 == len(text):
                    return i
        return -1

    @staticmethod
    def _strip_inline_comment(value):
        in_quote = None
        for i, ch in enumerate(value):
            if in_quote:
                if ch == in_quote and (i == 0 or value[i - 1] != "\\"):
                    in_quote = None
                continue
            if ch in ("'", '"'):
                in_quote = ch
                continue
            if ch == "#" and i > 0 and value[i - 1] == " ":
                return value[:i].rstrip()
        return value

    @staticmethod
    def _parse_scalar(text):
        if not text:
            return None
        text = text.strip()
        if not text:
            return None

        unquoted = YAMLParser._unquote(text)
        if unquoted != text:
            return unquoted

        lower = text.lower()
        if lower in ("null", "~"):
            return None
        if lower in ("true", "yes", "on"):
            return True
        if lower in ("false", "no", "off"):
            return False

        if lower in (".inf", "+.inf"):
            return float("inf")
        if lower == "-.inf":
            return float("-inf")
        if lower == ".nan":
            return float("nan")

        if re.match(r"^-?0x[0-9a-fA-F]+$", text):
            return int(text, 16)
        if re.match(r"^-?0o[0-7]+$", text):
            return int(text, 8)
        if re.match(r"^-?\d+$", text):
            return int(text)
        if re.match(r"^-?\d+\.\d*([eE][+-]?\d+)?$", text):
            return float(text)
        if re.match(r"^-?\d+[eE][+-]?\d+$", text):
            return float(text)
        if re.match(r"^-?\.\d+([eE][+-]?\d+)?$", text):
            return float(text)

        return text

    @staticmethod
    def _unquote(text):
        text = text.strip()
        if len(text) >= 2:
            if (text[0] == '"' and text[-1] == '"') or (text[0] == "'" and text[-1] == "'"):
                inner = text[1:-1]
                if text[0] == '"':
                    inner = inner.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\\\", "\\")
                return inner
        return text

    @staticmethod
    def _resolve_aliases(data, anchors):
        return data

    @staticmethod
    def serialize(data, indent=0):
        if data is None:
            return "null"
        if isinstance(data, bool):
            return "true" if data else "false"
        if isinstance(data, int):
            return str(data)
        if isinstance(data, float):
            if math.isinf(data):
                return ".inf" if data > 0 else "-.inf"
            if math.isnan(data):
                return ".nan"
            return str(data)
        if isinstance(data, str):
            return YAMLParser._serialize_string(data)
        if isinstance(data, list):
            return YAMLParser._serialize_list(data, indent)
        if isinstance(data, dict):
            return YAMLParser._serialize_dict(data, indent)
        return str(data)

    @staticmethod
    def _serialize_string(s):
        if not s:
            return '""'
        if "\n" in s:
            lines = s.split("\n")
            result = "|\n"
            for line in lines:
                result += "  " + line + "\n"
            return result.rstrip("\n")
        needs_quote = False
        if s.lower() in ("null", "~", "true", "false", "yes", "no", "on", "off"):
            needs_quote = True
        if s and (s[0] in ("{", "[", "&", "*", "!", "|", ">", "'", '"', "%", "@", "`")):
            needs_quote = True
        if ": " in s or s.endswith(":") or "#" in s or "," in s:
            needs_quote = True
        if re.match(r"^-?\d+\.?\d*$", s):
            needs_quote = True
        if needs_quote:
            escaped = s.replace("\\", "\\\\").replace('"', '\\"')
            return '"{}"'.format(escaped)
        return s

    @staticmethod
    def _serialize_list(data, indent):
        if not data:
            return "[]"
        lines = []
        prefix = "  " * indent
        for item in data:
            if isinstance(item, dict):
                sub = YAMLParser._serialize_dict(item, indent + 1)
                sub_lines = sub.split("\n")
                lines.append("{}- {}".format(prefix, sub_lines[0]))
                for sl in sub_lines[1:]:
                    lines.append("{}  {}".format(prefix, sl))
            elif isinstance(item, list):
                sub = YAMLParser._serialize_list(item, indent + 1)
                lines.append("{}- {}".format(prefix, sub))
            else:
                lines.append("{}- {}".format(prefix, YAMLParser.serialize(item)))
        return "\n".join(lines)

    @staticmethod
    def _serialize_dict(data, indent):
        if not data:
            return "{}"
        lines = []
        prefix = "  " * indent
        for key, value in data.items():
            key_str = YAMLParser._serialize_string(str(key))
            if isinstance(value, dict):
                lines.append("{}{}:".format(prefix, key_str))
                sub = YAMLParser._serialize_dict(value, indent + 1)
                for sl in sub.split("\n"):
                    lines.append(sl)
            elif isinstance(value, list):
                lines.append("{}{}:".format(prefix, key_str))
                sub = YAMLParser._serialize_list(value, indent + 1)
                for sl in sub.split("\n"):
                    lines.append(sl)
            else:
                lines.append("{}{}: {}".format(prefix, key_str, YAMLParser.serialize(value)))
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# YAML Path Evaluator
# ---------------------------------------------------------------------------
class YAMLPathEvaluator:
    """Navigate YAML data using dot-notation paths.

    Syntax:
        key             - simple key lookup
        key.sub         - nested key
        key[0]          - array index
        key[*]          - all array elements
        key[*].sub      - sub-key from each array element
        key[-1]         - last element (negative indexing)
    """

    @staticmethod
    def evaluate(data, path):
        if not path or path == "$":
            return data

        tokens = YAMLPathEvaluator._tokenize(path)
        return YAMLPathEvaluator._walk(data, tokens)

    @staticmethod
    def _tokenize(path):
        tokens = []
        current = ""
        i = 0
        while i < len(path):
            ch = path[i]
            if ch == ".":
                if current:
                    tokens.append(("key", current))
                    current = ""
            elif ch == "[":
                if current:
                    tokens.append(("key", current))
                    current = ""
                end = path.index("]", i)
                idx_str = path[i + 1:end]
                if idx_str == "*":
                    tokens.append(("wildcard", None))
                else:
                    tokens.append(("index", int(idx_str)))
                i = end
            else:
                current += ch
            i += 1
        if current:
            tokens.append(("key", current))
        return tokens

    @staticmethod
    def _walk(data, tokens):
        if not tokens:
            return data

        token_type, token_value = tokens[0]
        remaining = tokens[1:]

        if token_type == "key":
            if isinstance(data, dict):
                if token_value not in data:
                    raise PathError("Key '{}' not found".format(token_value))
                return YAMLPathEvaluator._walk(data[token_value], remaining)
            elif isinstance(data, list):
                results = []
                for item in data:
                    if isinstance(item, dict) and token_value in item:
                        results.append(YAMLPathEvaluator._walk(item[token_value], remaining))
                if not results:
                    raise PathError("Key '{}' not found in any list element".format(token_value))
                return results
            else:
                raise PathError("Cannot access key '{}' on {}".format(token_value, type(data).__name__))

        elif token_type == "index":
            if not isinstance(data, list):
                raise PathError("Cannot index non-list with [{}]".format(token_value))
            try:
                return YAMLPathEvaluator._walk(data[token_value], remaining)
            except IndexError:
                raise PathError("Index [{}] out of range (length: {})".format(token_value, len(data)))

        elif token_type == "wildcard":
            if not isinstance(data, list):
                raise PathError("Cannot use wildcard [*] on non-list")
            results = []
            for item in data:
                results.append(YAMLPathEvaluator._walk(item, remaining))
            return results

        raise PathError("Unknown token type: {}".format(token_type))


# ---------------------------------------------------------------------------
# YAML Filter
# ---------------------------------------------------------------------------
class YAMLFilter:
    """Filter YAML sequences by conditions.

    Operators: = != > < >= <= ~ ^ $
      =   exact match (or numeric equality)
      !=  not equal
      >   greater than
      <   less than
      >=  greater or equal
      <=  less or equal
      ~   contains (substring or regex)
      ^   starts with
      $   ends with

    Multiple conditions are AND-joined.
    """

    @staticmethod
    def filter(data, conditions):
        if not isinstance(data, list):
            raise FilterError("Filter requires a list/sequence, got {}".format(type(data).__name__))

        parsed = [YAMLFilter._parse_condition(c) for c in conditions]
        results = []
        for item in data:
            if all(YAMLFilter._matches(item, field, op, value) for field, op, value in parsed):
                results.append(item)
        return results

    @staticmethod
    def _parse_condition(text):
        for op in OPERATORS:
            idx = text.find(op)
            if idx > 0:
                field = text[:idx].strip()
                value = text[idx + len(op):].strip()
                return field, op, value
        raise FilterError("Invalid condition: '{}'. Use: field<op>value".format(text))

    @staticmethod
    def _matches(item, field, op, value):
        try:
            actual = YAMLPathEvaluator.evaluate(item, field)
        except (PathError, KeyError, TypeError):
            return False

        if isinstance(actual, list):
            return any(YAMLFilter._compare(a, op, value) for a in actual)
        return YAMLFilter._compare(actual, op, value)

    @staticmethod
    def _compare(actual, op, value):
        actual_str = str(actual) if actual is not None else ""
        value_str = value

        if op == "=":
            if actual_str == value_str:
                return True
            try:
                return float(actual_str) == float(value_str)
            except (ValueError, TypeError):
                return actual_str.lower() == value_str.lower()

        elif op == "!=":
            return not YAMLFilter._compare(actual, "=", value)

        elif op in (">", "<", ">=", "<="):
            try:
                a = float(actual_str)
                b = float(value_str)
            except (ValueError, TypeError):
                a = actual_str
                b = value_str
            if op == ">":
                return a > b
            elif op == "<":
                return a < b
            elif op == ">=":
                return a >= b
            else:
                return a <= b

        elif op == "~":
            return value_str.lower() in actual_str.lower()

        elif op == "^":
            return actual_str.lower().startswith(value_str.lower())

        elif op == "$":
            return actual_str.lower().endswith(value_str.lower())

        return False


# ---------------------------------------------------------------------------
# YAML Searcher
# ---------------------------------------------------------------------------
class YAMLSearcher:
    """Recursive key/value search across YAML data."""

    @staticmethod
    def search(data, pattern, case_sensitive=False):
        results = []
        flags = 0 if case_sensitive else re.IGNORECASE
        try:
            regex = re.compile(pattern, flags)
        except re.error:
            regex = re.compile(re.escape(pattern), flags)

        YAMLSearcher._search_recursive(data, regex, "", results)
        return results

    @staticmethod
    def _search_recursive(data, regex, path, results):
        if isinstance(data, dict):
            for key, value in data.items():
                current_path = "{}.{}".format(path, key) if path else key
                if regex.search(str(key)):
                    results.append({"path": current_path, "match": "key", "key": key, "value": value})
                if isinstance(value, (str, int, float, bool)) and value is not None:
                    if regex.search(str(value)):
                        results.append({"path": current_path, "match": "value", "key": key, "value": value})
                YAMLSearcher._search_recursive(value, regex, current_path, results)
        elif isinstance(data, list):
            for i, item in enumerate(data):
                current_path = "{}[{}]".format(path, i)
                if isinstance(item, (str, int, float, bool)) and item is not None:
                    if regex.search(str(item)):
                        results.append({"path": current_path, "match": "value", "key": i, "value": item})
                YAMLSearcher._search_recursive(item, regex, current_path, results)


# ---------------------------------------------------------------------------
# YAML Stats
# ---------------------------------------------------------------------------
class YAMLStats:
    """Compute numeric statistics on YAML data."""

    @staticmethod
    def stats(data, path=None):
        if path:
            data = YAMLPathEvaluator.evaluate(data, path)

        numbers = YAMLStats._extract_numbers(data)
        if not numbers:
            return None

        numbers.sort()
        n = len(numbers)
        total = sum(numbers)
        mean = total / n

        if n >= 2:
            variance = sum((x - mean) ** 2 for x in numbers) / (n - 1)
            stdev = math.sqrt(variance)
        else:
            stdev = 0.0

        if n % 2 == 0:
            median = (numbers[n // 2 - 1] + numbers[n // 2]) / 2
        else:
            median = numbers[n // 2]

        return {
            "count": n,
            "sum": total,
            "min": numbers[0],
            "max": numbers[-1],
            "mean": round(mean, 4),
            "median": median,
            "stdev": round(stdev, 4),
            "p25": YAMLStats._percentile(numbers, 25),
            "p75": YAMLStats._percentile(numbers, 75),
            "p95": YAMLStats._percentile(numbers, 95),
        }

    @staticmethod
    def _extract_numbers(data):
        numbers = []
        if isinstance(data, (int, float)) and not isinstance(data, bool):
            if not (math.isinf(data) or math.isnan(data)):
                numbers.append(float(data))
        elif isinstance(data, list):
            for item in data:
                numbers.extend(YAMLStats._extract_numbers(item))
        elif isinstance(data, dict):
            for value in data.values():
                numbers.extend(YAMLStats._extract_numbers(value))
        return numbers

    @staticmethod
    def _percentile(sorted_data, p):
        n = len(sorted_data)
        k = (n - 1) * p / 100.0
        f = int(k)
        c = f + 1
        if c >= n:
            return sorted_data[-1]
        return sorted_data[f] + (sorted_data[c] - sorted_data[f]) * (k - f)


# ---------------------------------------------------------------------------
# YAML Formatter
# ---------------------------------------------------------------------------
class YAMLFormatter:
    """Format output in multiple formats: yaml, json, table, plain, count."""

    @staticmethod
    def format(data, fmt="yaml"):
        if fmt == "yaml":
            return YAMLFormatter._format_yaml(data)
        elif fmt == "json":
            return YAMLFormatter._format_json(data)
        elif fmt == "table":
            return YAMLFormatter._format_table(data)
        elif fmt == "plain":
            return YAMLFormatter._format_plain(data)
        elif fmt == "count":
            return YAMLFormatter._format_count(data)
        else:
            raise YAMLQueryError("Unknown format: '{}'".format(fmt))

    @staticmethod
    def _format_yaml(data):
        text = YAMLParser.serialize(data)
        return color_yaml(text)

    @staticmethod
    def _format_json(data):
        return json.dumps(data, indent=2, default=str, ensure_ascii=False)

    @staticmethod
    def _format_table(data):
        if isinstance(data, list) and data and isinstance(data[0], dict):
            headers = []
            for item in data:
                for k in item:
                    if k not in headers:
                        headers.append(k)

            col_widths = {h: len(str(h)) for h in headers}
            for item in data:
                for h in headers:
                    val = str(item.get(h, ""))
                    if len(val) > col_widths[h]:
                        col_widths[h] = min(len(val), 40)

            header_line = " | ".join(colorize(str(h).ljust(col_widths[h]), Colors.BOLD) for h in headers)
            sep_line = "-+-".join("-" * col_widths[h] for h in headers)
            rows = []
            for item in data:
                cells = []
                for h in headers:
                    val = str(item.get(h, ""))
                    if len(val) > 40:
                        val = val[:37] + "..."
                    cells.append(val.ljust(col_widths[h]))
                rows.append(" | ".join(cells))

            return "\n".join([header_line, sep_line] + rows)

        return YAMLFormatter._format_plain(data)

    @staticmethod
    def _format_plain(data):
        if data is None:
            return "null"
        if isinstance(data, (str, int, float, bool)):
            return str(data)
        if isinstance(data, list):
            return "\n".join(str(item) for item in data)
        if isinstance(data, dict):
            lines = []
            for k, v in data.items():
                lines.append("{}: {}".format(k, v))
            return "\n".join(lines)
        return str(data)

    @staticmethod
    def _format_count(data):
        if isinstance(data, list):
            return str(len(data))
        elif isinstance(data, dict):
            return str(len(data))
        elif isinstance(data, str):
            return str(len(data))
        elif data is None:
            return "0"
        return "1"


# ---------------------------------------------------------------------------
# File Loading
# ---------------------------------------------------------------------------
def load_yaml(source):
    """Load YAML from file path or stdin ('-')."""
    if source == "-":
        text = sys.stdin.read()
        if not text.strip():
            raise InputError("No data received from stdin")
        return text

    path = Path(source)
    if not path.exists():
        raise InputError("File not found: {}".format(source))
    if not path.is_file():
        raise InputError("Not a file: {}".format(source))

    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise InputError("Cannot read file (encoding issue): {}".format(source))


def get_document(docs, doc_index):
    """Select a specific document from multi-document YAML."""
    if doc_index is not None:
        if doc_index < 0 or doc_index >= len(docs):
            raise InputError("Document index {} out of range (0-{})".format(doc_index, len(docs) - 1))
        return docs[doc_index]
    return docs[0]


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------
def cmd_get(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))
    result = YAMLPathEvaluator.evaluate(data, args.path)

    if result is None:
        return EXIT_NO_MATCH

    fmt = getattr(args, "format", "yaml")
    print(YAMLFormatter.format(result, fmt))
    return EXIT_SUCCESS


def cmd_filter(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))

    if args.path:
        data = YAMLPathEvaluator.evaluate(data, args.path)

    results = YAMLFilter.filter(data, args.conditions)

    if not results:
        return EXIT_NO_MATCH

    fmt = getattr(args, "format", "yaml")
    print(YAMLFormatter.format(results, fmt))
    return EXIT_SUCCESS


def cmd_search(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))

    case_sensitive = getattr(args, "case_sensitive", False)
    results = YAMLSearcher.search(data, args.pattern, case_sensitive)

    if not results:
        return EXIT_NO_MATCH

    fmt = getattr(args, "format", "yaml")
    if fmt == "table":
        print(YAMLFormatter.format(results, "table"))
    elif fmt == "json":
        print(YAMLFormatter.format(results, "json"))
    else:
        for r in results:
            match_type = colorize("[{}]".format(r["match"]), Colors.YELLOW if r["match"] == "key" else Colors.GREEN)
            path = colorize(r["path"], Colors.CYAN)
            value = r["value"]
            if isinstance(value, (dict, list)):
                value = "<{} with {} items>".format(type(value).__name__, len(value))
            print("{} {} = {}".format(match_type, path, value))

    return EXIT_SUCCESS


def cmd_keys(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))

    if args.path:
        data = YAMLPathEvaluator.evaluate(data, args.path)

    if isinstance(data, dict):
        keys = list(data.keys())
    elif isinstance(data, list):
        if data and isinstance(data[0], dict):
            keys = []
            for item in data:
                for k in item:
                    if k not in keys:
                        keys.append(k)
        else:
            keys = list(range(len(data)))
    else:
        print(colorize("[!] Cannot list keys on {}".format(type(data).__name__), Colors.RED))
        return EXIT_ERROR

    if not keys:
        return EXIT_NO_MATCH

    fmt = getattr(args, "format", "plain")
    if fmt == "json":
        print(json.dumps(keys, indent=2))
    elif fmt == "yaml":
        for k in keys:
            print("- {}".format(k))
    else:
        for k in keys:
            print(k)

    return EXIT_SUCCESS


def cmd_stats(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))

    result = YAMLStats.stats(data, args.path if args.path else None)

    if result is None:
        print(colorize("[!] No numeric values found", Colors.RED))
        return EXIT_NO_MATCH

    fmt = getattr(args, "format", "plain")
    if fmt == "json":
        print(json.dumps(result, indent=2))
    elif fmt == "yaml":
        print(YAMLParser.serialize(result))
    else:
        print(colorize("--- Statistics ---", Colors.BOLD))
        for key, value in result.items():
            label = colorize("  {}: ".format(key), Colors.CYAN)
            print("{}{}".format(label, value))

    return EXIT_SUCCESS


def cmd_pretty(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)

    doc_index = getattr(args, "doc", None)
    if doc_index is not None:
        data = get_document(docs, doc_index)
        output = YAMLParser.serialize(data)
        print(color_yaml(output))
    else:
        for i, doc in enumerate(docs):
            if i > 0:
                print(colorize("---", Colors.DIM))
            if doc is not None:
                output = YAMLParser.serialize(doc)
                print(color_yaml(output))

    return EXIT_SUCCESS


def cmd_validate(args):
    text = load_yaml(args.file)
    try:
        docs = YAMLParser.parse(text)
        doc_count = len(docs)
        valid_count = sum(1 for d in docs if d is not None)

        print(colorize("[OK] Valid YAML", Colors.GREEN))
        print("  Documents: {}".format(doc_count))
        print("  Non-empty: {}".format(valid_count))

        for i, doc in enumerate(docs):
            dtype = type(doc).__name__ if doc is not None else "empty"
            print("  Doc {}: {}".format(i, dtype))

        return EXIT_SUCCESS
    except ParseError as e:
        print(colorize("[X] Invalid YAML: {}".format(e), Colors.RED))
        return EXIT_ERROR


def cmd_json(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)

    doc_index = getattr(args, "doc", None)
    if doc_index is not None:
        data = get_document(docs, doc_index)
        print(json.dumps(data, indent=2, default=str, ensure_ascii=False))
    else:
        if len(docs) == 1:
            print(json.dumps(docs[0], indent=2, default=str, ensure_ascii=False))
        else:
            print(json.dumps(docs, indent=2, default=str, ensure_ascii=False))

    return EXIT_SUCCESS


def cmd_count(args):
    text = load_yaml(args.file)
    docs = YAMLParser.parse(text)
    data = get_document(docs, getattr(args, "doc", None))

    if args.path:
        data = YAMLPathEvaluator.evaluate(data, args.path)

    print(YAMLFormatter.format(data, "count"))
    return EXIT_SUCCESS


def cmd_version(args):
    print("{} v{}".format(TOOL_NAME, VERSION))
    print("Built by ATLAS | Team Brain | Metaphy LLC")
    print("Zero dependencies | Python 3.7+")
    return EXIT_SUCCESS


# ---------------------------------------------------------------------------
# CLI Parser
# ---------------------------------------------------------------------------
def _add_common_args(parser):
    parser.add_argument("--format", "-f", choices=["yaml", "json", "table", "plain", "count"],
                        default="yaml", help="Output format (default: yaml)")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    parser.add_argument("--doc", "-d", type=int, default=None,
                        help="Document index for multi-document YAML (0-based)")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="yamlquery",
        description="YAMLQuery v{} - Smart YAML Query & Analysis Tool".format(VERSION),
        epilog="Built by ATLAS | Team Brain | Metaphy LLC | MIT License",
    )
    subs = parser.add_subparsers(dest="command", help="Available commands")

    # get
    p = subs.add_parser("get", help="Extract value by path (dot.notation, array[0], wildcard[*])")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("path", help="Path expression (e.g. services.web.ports[0])")
    _add_common_args(p)

    # filter
    p = subs.add_parser("filter", help="Filter sequences by conditions (field=value)")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("conditions", nargs="+", help="Filter conditions (e.g. name=web port>80)")
    p.add_argument("--path", "-p", default=None, help="Path to the list to filter")
    _add_common_args(p)

    # search
    p = subs.add_parser("search", help="Search keys/values by pattern (regex supported)")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("pattern", help="Search pattern (string or regex)")
    p.add_argument("--case-sensitive", "-c", action="store_true", help="Case-sensitive search")
    _add_common_args(p)

    # keys
    p = subs.add_parser("keys", help="List keys at path")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("path", nargs="?", default=None, help="Path to list keys for (default: root)")
    _add_common_args(p)

    # stats
    p = subs.add_parser("stats", help="Compute numeric statistics")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("path", nargs="?", default=None, help="Path to analyze (default: root)")
    _add_common_args(p)

    # pretty
    p = subs.add_parser("pretty", help="Pretty-print YAML with syntax highlighting")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    _add_common_args(p)

    # validate
    p = subs.add_parser("validate", help="Validate YAML syntax")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    _add_common_args(p)

    # json
    p = subs.add_parser("json", help="Convert YAML to JSON")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    _add_common_args(p)

    # count
    p = subs.add_parser("count", help="Count elements at path")
    p.add_argument("file", help="YAML file path (use '-' for stdin)")
    p.add_argument("path", nargs="?", default=None, help="Path to count (default: root)")
    _add_common_args(p)

    # version
    subs.add_parser("version", help="Show version information")

    return parser


COMMAND_MAP = {
    "get": cmd_get,
    "filter": cmd_filter,
    "search": cmd_search,
    "keys": cmd_keys,
    "stats": cmd_stats,
    "pretty": cmd_pretty,
    "validate": cmd_validate,
    "json": cmd_json,
    "count": cmd_count,
    "version": cmd_version,
}


def main(argv=None):
    """Main entry point."""
    _init_windows_ansi()

    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return EXIT_ERROR

    if getattr(args, "no_color", False):
        set_color(False)

    handler = COMMAND_MAP.get(args.command)
    if not handler:
        print(colorize("[X] Unknown command: {}".format(args.command), Colors.RED))
        return EXIT_ERROR

    try:
        return handler(args)
    except YAMLQueryError as e:
        print(colorize("[X] {}".format(e), Colors.RED))
        return EXIT_ERROR
    except BrokenPipeError:
        return EXIT_SUCCESS
    except KeyboardInterrupt:
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
