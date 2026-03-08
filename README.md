# YAMLQuery v1.0.0

**Smart YAML Query & Analysis Tool**

Query, filter, search, validate, and transform YAML files from the command line or Python. Zero external dependencies with a built-in YAML parser that handles real-world configs (Docker Compose, Kubernetes, GitHub Actions, Ansible, and more).

Part of the **Data Query Trilogy**: [JSONQuery](https://github.com/DonkRonk17/JSONQuery) | [CSVQuery](https://github.com/DonkRonk17/CSVQuery) | **YAMLQuery**

---

## Features

- **10 CLI Commands** - get, filter, search, keys, stats, pretty, validate, json, count, version
- **Built-in YAML Parser** - No PyYAML or external dependencies required
- **Path Navigation** - Dot-notation with array indexing and wildcards (`services.web.ports[0]`)
- **9 Filter Operators** - `=` `!=` `>` `<` `>=` `<=` `~` `^` `$`
- **Multi-Document Support** - Process YAML files with `---` separators (K8s manifests)
- **5 Output Formats** - yaml, json, table, plain, count
- **Numeric Statistics** - count, sum, min, max, mean, median, stdev, percentiles
- **Regex Search** - Search keys and values with regex patterns
- **Stdin Support** - Pipe-friendly for DevOps workflows
- **Syntax Highlighting** - Color-coded YAML output (auto-detects terminal)
- **151 Tests** - Comprehensive test suite, 100% pass rate
- **Zero Dependencies** - Pure Python 3.7+ stdlib only

---

## Installation

### Quick Start (Single File)

```bash
# Download the script
curl -O https://raw.githubusercontent.com/DonkRonk17/YAMLQuery/main/yamlquery.py

# Make executable (Linux/Mac)
chmod +x yamlquery.py

# Run it
python yamlquery.py version
```

### Clone Repository

```bash
git clone https://github.com/DonkRonk17/YAMLQuery.git
cd YAMLQuery
python yamlquery.py version
```

### Install as Package

```bash
git clone https://github.com/DonkRonk17/YAMLQuery.git
cd YAMLQuery
pip install -e .
yamlquery version
```

---

## Quick Start

### Extract a Value

```bash
# Get a specific value from a Docker Compose file
python yamlquery.py get docker-compose.yaml services.web.image
# Output: nginx:alpine

# Get a nested value
python yamlquery.py get docker-compose.yaml services.db.environment.POSTGRES_DB
# Output: myapp
```

### Filter a List

```bash
# Filter users by role
python yamlquery.py filter users.yaml "role=admin" --path users
# Output: matching items in YAML format

# Filter with multiple conditions (AND logic)
python yamlquery.py filter users.yaml "role=admin" "age>30" --path users
```

### Search Across All Data

```bash
# Find all keys/values matching a pattern
python yamlquery.py search config.yaml port
# Output: all matches with paths
```

### Validate YAML Syntax

```bash
python yamlquery.py validate myfile.yaml
# Output: [OK] Valid YAML | Documents: 1 | Non-empty: 1
```

---

## Commands Reference

### 1. `get` - Extract Value by Path

Extract a specific value using dot-notation path syntax.

```bash
yamlquery get <file> <path> [--format FORMAT] [--doc N]
```

**Path Syntax:**
| Pattern | Description | Example |
|---------|-------------|---------|
| `key` | Simple key lookup | `name` |
| `key.sub` | Nested key | `services.web` |
| `key[0]` | Array index (0-based) | `ports[0]` |
| `key[-1]` | Last element | `ports[-1]` |
| `key[*]` | All elements (wildcard) | `ports[*]` |
| `key[*].sub` | Sub-key from each element | `users[*].name` |
| `a.b.c[0].d` | Complex nested path | `spec.containers[0].image` |

**Examples:**

```bash
# Simple value
yamlquery get config.yaml version
# "3.8"

# Nested value
yamlquery get docker-compose.yaml services.web.image
# nginx:alpine

# Array element
yamlquery get k8s.yaml spec.template.spec.containers[0].image
# nginx:1.25

# All names from a list
yamlquery get users.yaml users[*].name --format plain
# Alice
# Bob
# Charlie

# Output as JSON
yamlquery get config.yaml services --format json
```

### 2. `filter` - Filter Sequences

Filter lists/sequences by one or more conditions.

```bash
yamlquery filter <file> <conditions...> [--path PATH] [--format FORMAT]
```

**Operators:**
| Operator | Description | Example |
|----------|-------------|---------|
| `=` | Equals | `role=admin` |
| `!=` | Not equals | `status!=inactive` |
| `>` | Greater than | `age>30` |
| `<` | Less than | `price<100` |
| `>=` | Greater or equal | `score>=90` |
| `<=` | Less or equal | `priority<=3` |
| `~` | Contains | `name~alice` |
| `^` | Starts with | `email^admin` |
| `$` | Ends with | `file$.yaml` |

**Examples:**

```bash
# Filter by equality
yamlquery filter users.yaml "role=admin" --path users

# Multiple conditions (AND)
yamlquery filter users.yaml "role=admin" "age>30" --path users

# Contains substring
yamlquery filter services.yaml "image~nginx" --path services

# Output as table
yamlquery filter users.yaml "age>=25" --path users --format table

# Output as JSON
yamlquery filter users.yaml "score>90" --path users --format json
```

### 3. `search` - Search Keys and Values

Recursive search across all keys and values with regex support.

```bash
yamlquery search <file> <pattern> [--case-sensitive] [--format FORMAT]
```

**Examples:**

```bash
# Search for any key or value matching "port"
yamlquery search docker-compose.yaml port

# Case-sensitive search
yamlquery search config.yaml DEBUG --case-sensitive

# Regex pattern
yamlquery search config.yaml "^DB_"

# Output as JSON
yamlquery search config.yaml host --format json
```

### 4. `keys` - List Keys

List all keys at a given path (or root).

```bash
yamlquery keys <file> [path] [--format FORMAT]
```

**Examples:**

```bash
# Root-level keys
yamlquery keys docker-compose.yaml
# version, services, volumes

# Keys under a path
yamlquery keys docker-compose.yaml services.web
# image, ports, environment, volumes, restart

# As JSON
yamlquery keys docker-compose.yaml services --format json
```

### 5. `stats` - Numeric Statistics

Compute statistics on numeric values.

```bash
yamlquery stats <file> [path] [--format FORMAT]
```

**Output Fields:** count, sum, min, max, mean, median, stdev, p25, p75, p95

**Examples:**

```bash
# Stats on a list of scores
yamlquery stats scores.yaml scores
# count: 4, sum: 370, min: 85.0, max: 100.0, mean: 92.5, ...

# Stats on all numeric values in file
yamlquery stats config.yaml

# Output as JSON
yamlquery stats data.yaml values --format json
```

### 6. `pretty` - Pretty-Print

Pretty-print YAML with syntax highlighting (colors auto-detected).

```bash
yamlquery pretty <file> [--doc N] [--no-color]
```

**Examples:**

```bash
# Pretty-print a config file
yamlquery pretty docker-compose.yaml

# Pretty-print specific document from multi-doc file
yamlquery pretty k8s-manifests.yaml --doc 1

# No colors (for piping)
yamlquery pretty config.yaml --no-color
```

### 7. `validate` - Validate Syntax

Check if a YAML file is syntactically valid.

```bash
yamlquery validate <file>
```

**Examples:**

```bash
yamlquery validate docker-compose.yaml
# [OK] Valid YAML
#   Documents: 1
#   Non-empty: 1
#   Doc 0: dict

yamlquery validate k8s-manifests.yaml
# [OK] Valid YAML
#   Documents: 2
#   Non-empty: 2
#   Doc 0: dict
#   Doc 1: dict
```

### 8. `json` - Convert to JSON

Convert YAML to JSON output.

```bash
yamlquery json <file> [--doc N]
```

**Examples:**

```bash
# Convert entire file to JSON
yamlquery json config.yaml

# Convert specific document
yamlquery json k8s.yaml --doc 0

# Pipe to jq for further processing
yamlquery json config.yaml | jq '.services'
```

### 9. `count` - Count Elements

Count elements at a path.

```bash
yamlquery count <file> [path]
```

**Examples:**

```bash
# Count root keys
yamlquery count config.yaml
# 3

# Count items in a list
yamlquery count users.yaml users
# 5

# Count keys in nested mapping
yamlquery count config.yaml services.web.environment
# 2
```

### 10. `version` - Show Version

```bash
yamlquery version
# YAMLQuery v1.0.0
# Built by ATLAS | Team Brain | Metaphy LLC
# Zero dependencies | Python 3.7+
```

---

## Global Options

| Option | Description |
|--------|-------------|
| `--format`, `-f` | Output format: yaml, json, table, plain, count |
| `--no-color` | Disable ANSI color output |
| `--doc`, `-d` | Select document index for multi-document YAML (0-based) |

---

## Multi-Document Support

YAML files can contain multiple documents separated by `---`. YAMLQuery handles these natively.

```yaml
# k8s-manifests.yaml
---
apiVersion: v1
kind: Service
metadata:
  name: my-service
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-deployment
```

```bash
# Get kind from first document (default)
yamlquery get k8s-manifests.yaml kind
# Service

# Get kind from second document
yamlquery get k8s-manifests.yaml kind --doc 1
# Deployment

# Validate shows document count
yamlquery validate k8s-manifests.yaml
# [OK] Valid YAML
#   Documents: 2
```

---

## Stdin Support

YAMLQuery accepts input from stdin using `-` as the file argument.

```bash
# Pipe from curl
curl -s https://raw.githubusercontent.com/docker/compose/master/docker-compose.yml | \
  yamlquery get - services

# Pipe from cat
cat config.yaml | yamlquery search - database

# Pipe from kubectl
kubectl get deployment my-app -o yaml | yamlquery get - spec.replicas
```

---

## Python API

YAMLQuery can be used as a Python library.

```python
from yamlquery import YAMLParser, YAMLPathEvaluator, YAMLFilter, YAMLSearcher, YAMLStats

# Parse YAML
text = open("config.yaml").read()
docs = YAMLParser.parse(text)
data = docs[0]

# Navigate paths
value = YAMLPathEvaluator.evaluate(data, "services.web.image")

# Filter lists
admins = YAMLFilter.filter(data["users"], ["role=admin"])

# Search
results = YAMLSearcher.search(data, "port")

# Statistics
stats = YAMLStats.stats(data, "scores")

# Serialize back to YAML
output = YAMLParser.serialize(data)
```

---

## Built-in YAML Parser

YAMLQuery includes a built-in YAML parser that handles the vast majority of real-world YAML files without requiring PyYAML or any external library.

### Supported Features

| Feature | Status | Notes |
|---------|--------|-------|
| Mappings (dicts) | Supported | Block and flow style |
| Sequences (lists) | Supported | Block and flow style |
| Scalars | Supported | String, int, float, bool, null |
| Multi-document (`---`) | Supported | Split and process independently |
| Document end (`...`) | Supported | Terminates current document |
| Anchors (`&name`) | Supported | Define reusable values |
| Aliases (`*name`) | Supported | Reference anchored values |
| Flow mappings (`{}`) | Supported | Inline dict syntax |
| Flow sequences (`[]`) | Supported | Inline list syntax |
| Comments (`#`) | Supported | Full-line and inline |
| Quoted strings | Supported | Single and double quotes |
| Escape sequences | Supported | `\n`, `\t`, `\\`, `\"` |
| Type inference | Supported | null, bool, int, float, hex, octal |
| Special floats | Supported | `.inf`, `-.inf`, `.nan` |
| Block scalars | Partial | `\|` and `>` with chomp indicators |

### Not Supported (Edge Cases)

- Complex mapping keys (multi-line keys)
- YAML tags (`!tag`)
- Merge keys (`<<:`)
- Extremely nested flow collections (>10 levels)

These features are rare in real-world YAML config files and will be addressed in future versions if needed.

---

## YAML Features Supported

### Scalar Types

```yaml
string: hello world
quoted: "has spaces"
integer: 42
negative: -17
hex: 0xFF
octal: 0o17
float: 3.14
scientific: 1.5e10
infinity: .inf
not_a_number: .nan
boolean_true: true
boolean_false: false
null_value: null
null_tilde: ~
yes_bool: yes
no_bool: no
```

### Nested Structures

```yaml
level1:
  level2:
    level3:
      deep: value
```

### Mixed Types

```yaml
config:
  name: MyApp
  port: 8080
  debug: true
  tags: [alpha, beta, gamma]
  database:
    host: localhost
    port: 5432
```

---

## Exit Codes

| Code | Meaning | When |
|------|---------|------|
| 0 | Success | Data found, YAML valid |
| 1 | No match | Empty result, no matches found |
| 2 | Error | Parse error, invalid path, bad input |

Use exit codes in scripts:

```bash
yamlquery validate config.yaml && echo "Valid!" || echo "Invalid!"

# Check if a key exists
yamlquery get config.yaml debug 2>/dev/null && echo "debug key exists"
```

---

## Real-World Use Cases

### DevOps: Docker Compose

```bash
# List all services
yamlquery keys docker-compose.yaml services

# Get image for a service
yamlquery get docker-compose.yaml services.web.image

# Find all port mappings
yamlquery search docker-compose.yaml port
```

### Kubernetes

```bash
# Get replica count
yamlquery get deployment.yaml spec.replicas

# Get container images
yamlquery get deployment.yaml spec.template.spec.containers[*].image --format plain

# Validate manifest
yamlquery validate manifest.yaml
```

### CI/CD Pipelines

```bash
# Get workflow name
yamlquery get .github/workflows/ci.yaml name

# List jobs
yamlquery keys .github/workflows/ci.yaml jobs

# Find all "uses" actions
yamlquery search .github/workflows/ci.yaml "uses"
```

### Ansible

```bash
# Get hosts
yamlquery get playbook.yaml "[0].hosts"

# Count tasks
yamlquery count playbook.yaml "[0].tasks"
```

---

## Testing

```bash
# Run all tests
python -m pytest test_yamlquery.py -v

# Quick check
python -m pytest test_yamlquery.py --tb=short

# Test count
python -m pytest test_yamlquery.py --co -q
# 151 tests collected
```

### Test Coverage

| Category | Tests | Description |
|----------|-------|-------------|
| Parser Basic | 9 | Mappings, sequences, empty/null input |
| Parser Types | 16 | Type inference (int, float, bool, null, hex, octal, special) |
| Multi-Document | 4 | Document splitting, separators, leading --- |
| Flow Collections | 5 | Inline {}, [], nested, empty |
| Quoting | 4 | Double/single quotes, escapes, special chars |
| Comments | 3 | Full-line, inline, between keys |
| Anchors | 2 | Basic anchors, value anchors |
| Serializer | 10 | Dict, list, null, bool, nested, special values |
| Path Evaluator | 13 | Keys, nesting, arrays, wildcards, errors |
| Filter | 14 | All 9 operators, AND logic, errors |
| Searcher | 9 | Key/value search, regex, case sensitivity |
| Stats | 9 | Basic stats, percentiles, edge cases |
| Formatter | 11 | All 5 formats, edge cases |
| File Loading | 3 | File read, missing file, directory |
| Document Selection | 4 | Index selection, default, out of range |
| CLI Integration | 15 | All 10 commands via main() |
| Edge Cases | 12 | Deep nesting, large lists, roundtrip, special chars |
| Real-World | 4 | Docker Compose, GitHub Actions, K8s, Ansible |
| **Total** | **151** | **100% pass rate** |

---

## Project Structure

```
YAMLQuery/
  yamlquery.py              # Main tool (single file, ~1400 LOC)
  test_yamlquery.py         # Test suite (151 tests)
  README.md                 # This file
  EXAMPLES.md               # 10+ working examples
  CHEAT_SHEET.txt           # Quick reference
  ARCHITECTURE.md           # Technical design
  BUILD_COVERAGE_PLAN.md    # Build plan
  BUILD_AUDIT.md            # Tool audit
  BUILD_REPORT.md           # Build report
  LICENSE                   # MIT License
  requirements.txt          # Dependencies (empty - zero deps!)
  setup.py                  # Package setup
  .gitignore                # Git ignores
  branding/
    BRANDING_PROMPTS.md     # DALL-E prompts
```

---

## Comparison with Alternatives

| Feature | YAMLQuery | yq | jq + yaml2json |
|---------|-----------|----|----|
| Dependencies | Zero | Go binary | Two tools |
| Install | `curl` one file | Package manager | Package manager |
| YAML Parser | Built-in | Built-in | External |
| Filter Syntax | Intuitive (`age>30`) | Complex expressions | Complex expressions |
| Multi-Document | Native | Native | Manual |
| Statistics | Built-in | None | None |
| Python API | Yes | No | No |
| Table Output | Yes | No | No |
| File Size | ~50KB | ~10MB | ~5MB each |

---

## Credits

- **Built by:** ATLAS (Cursor IDE, Claude)
- **Credit:** Logan Smith, Metaphy LLC, Team Brain
- **Architecture:** Based on JSONQuery/CSVQuery design patterns
- **YAML Parser:** Extended from DataConvert SimpleYAML
- **License:** MIT
- **Project:** [DonkRonk17/YAMLQuery](https://github.com/DonkRonk17/YAMLQuery)

---

## License

MIT License - see [LICENSE](LICENSE) for details.

Copyright (c) 2026 Logan Smith, Metaphy LLC

---

## Related Tools

- [JSONQuery](https://github.com/DonkRonk17/JSONQuery) - Smart JSON Query & Filter Tool
- [CSVQuery](https://github.com/DonkRonk17/CSVQuery) - Smart CSV/TSV Query & Analysis Tool
- [DataConvert](https://github.com/DonkRonk17/DataConvert) - Universal Data Format Converter

---

*For the Maximum Benefit of Life. One World. One Family. One Love.*
