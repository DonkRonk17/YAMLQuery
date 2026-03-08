# YAMLQuery v1.0.0 - Examples
## 10+ Working Examples with Expected Output

**Built by:** ATLAS | Team Brain | Metaphy LLC

---

## Example 1: Docker Compose - Get Service Image

**Input file:** `docker-compose.yaml`
```yaml
version: "3.8"
services:
  web:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
  api:
    image: node:18
    ports:
      - "3000:3000"
```

**Command:**
```bash
python yamlquery.py get docker-compose.yaml services.web.image
```

**Expected Output:**
```
nginx:alpine
```

---

## Example 2: Docker Compose - List All Service Names

**Command:**
```bash
python yamlquery.py keys docker-compose.yaml services
```

**Expected Output:**
```
web
api
```

---

## Example 3: Filter Users by Role

**Input file:** `users.yaml`
```yaml
users:
  - name: Alice
    age: 30
    role: admin
    score: 95.5
  - name: Bob
    age: 25
    role: user
    score: 82.3
  - name: Charlie
    age: 35
    role: admin
    score: 91.0
  - name: Diana
    age: 28
    role: user
    score: 88.7
  - name: Eve
    age: 32
    role: moderator
    score: 76.2
```

**Command:**
```bash
python yamlquery.py filter users.yaml "role=admin" --path users --format json
```

**Expected Output:**
```json
[
  {
    "name": "Alice",
    "age": 30,
    "role": "admin",
    "score": 95.5
  },
  {
    "name": "Charlie",
    "age": 35,
    "role": "admin",
    "score": 91.0
  }
]
```

---

## Example 4: Multi-Condition Filter (AND)

**Command:**
```bash
python yamlquery.py filter users.yaml "age>30" --path users --format table --no-color
```

**Expected Output:**
```
name    | age | role      | score
--------+-----+-----------+------
Charlie | 35  | admin     | 91.0
Eve     | 32  | moderator | 76.2
```

---

## Example 5: Search Across All Data

**Command:**
```bash
python yamlquery.py search docker-compose.yaml port --no-color
```

**Expected Output:**
```
[key] services.web.ports = <list with 2 items>
[key] services.api.ports = <list with 1 items>
```

---

## Example 6: Kubernetes Multi-Document

**Input file:** `k8s.yaml`
```yaml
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
spec:
  replicas: 3
```

**Command:**
```bash
python yamlquery.py get k8s.yaml kind --doc 0
```

**Expected Output:**
```
Service
```

**Command:**
```bash
python yamlquery.py get k8s.yaml kind --doc 1
```

**Expected Output:**
```
Deployment
```

---

## Example 7: Numeric Statistics

**Command:**
```bash
python yamlquery.py stats users.yaml users --no-color
```

**Expected Output:**
```
--- Statistics ---
  count: 10
  sum: 583.7
  min: 25.0
  max: 95.5
  mean: 58.37
  median: 55.6
  stdev: 30.4341
  p25: 30.5
  p75: 87.1
  p95: 93.475
```

---

## Example 8: Validate YAML Syntax

**Command:**
```bash
python yamlquery.py validate k8s.yaml --no-color
```

**Expected Output:**
```
[OK] Valid YAML
  Documents: 2
  Non-empty: 2
  Doc 0: dict
  Doc 1: dict
```

---

## Example 9: Convert YAML to JSON

**Command:**
```bash
python yamlquery.py json docker-compose.yaml --no-color
```

**Expected Output:**
```json
{
  "version": "3.8",
  "services": {
    "web": {
      "image": "nginx:alpine",
      "ports": ["80:80", "443:443"]
    },
    "api": {
      "image": "node:18",
      "ports": ["3000:3000"]
    }
  }
}
```

---

## Example 10: Wildcard Array Access

**Command:**
```bash
python yamlquery.py get users.yaml "users[*].name" --format plain --no-color
```

**Expected Output:**
```
Alice
Bob
Charlie
Diana
Eve
```

---

## Example 11: Count Elements

**Command:**
```bash
python yamlquery.py count users.yaml users
```

**Expected Output:**
```
5
```

---

## Example 12: Pretty-Print with Highlighting

**Command:**
```bash
python yamlquery.py pretty docker-compose.yaml --no-color
```

**Expected Output:**
```yaml
version: "3.8"
services:
  web:
    image: nginx:alpine
    ports:
      - 80:80
      - 443:443
  api:
    image: node:18
    ports:
      - 3000:3000
```

---

## Example 13: Stdin Pipe

**Command:**
```bash
echo "name: test" | python yamlquery.py get - name --no-color
```

**Expected Output:**
```
test
```

---

## Example 14: Python API Usage

```python
from yamlquery import YAMLParser, YAMLPathEvaluator, YAMLFilter, YAMLSearcher, YAMLStats

# Parse YAML string
text = """
users:
  - name: Alice
    age: 30
  - name: Bob
    age: 25
"""
docs = YAMLParser.parse(text)
data = docs[0]

# Navigate with path
names = YAMLPathEvaluator.evaluate(data, "users[*].name")
print(names)  # ['Alice', 'Bob']

# Filter
young = YAMLFilter.filter(data["users"], ["age<30"])
print(young)  # [{'name': 'Bob', 'age': 25}]

# Search
results = YAMLSearcher.search(data, "Alice")
print(results[0]["path"])  # users[0].name

# Stats
stats = YAMLStats.stats(data, "users")
print(stats["mean"])  # 27.5

# Serialize back to YAML
output = YAMLParser.serialize(data)
print(output)
```

---

## Example 15: GitHub Actions Workflow Query

**Input file:** `.github/workflows/ci.yaml`
```yaml
name: CI Pipeline
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest -v
```

**Commands:**
```bash
# Get workflow name
python yamlquery.py get ci.yaml name
# CI Pipeline

# Get runner OS
python yamlquery.py get ci.yaml jobs.test.runs-on
# ubuntu-latest

# Count steps
python yamlquery.py count ci.yaml jobs.test.steps
# 3

# Search for "uses" actions
python yamlquery.py search ci.yaml uses --no-color
# [key] jobs.test.steps[0].uses = actions/checkout@v4
```

---

*Built by ATLAS | Team Brain | Metaphy LLC*
*For the Maximum Benefit of Life.*
