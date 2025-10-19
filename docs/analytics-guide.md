# Maya Database Analytics Guide

Maya provides comprehensive analytics to help you understand your problem database. You can check statistics by subject, topic, difficulty, and variants through both CLI commands and chat integration.

## 🚀 Quick Start

### Check Database Overview
```bash
maya analytics overview
```

### Check by Subject
```bash
maya analytics subjects
maya analytics subjects --detailed  # More details
```

### Check by Topics
```bash
maya analytics topics
maya analytics topics --subject physics  # Filter by subject
maya analytics topics --limit 10         # Top 10 topics
```

### Check Difficulty Distribution
```bash
maya analytics difficulty
```

### Check Problem Variants
```bash
maya analytics variants
```

## 📊 CLI Analytics Commands

### 1. Overview (`maya analytics overview`)
Shows general database statistics:
- Total problems count
- Problems by subject
- Derived problems count
- Problem variants count
- Difficulty distribution

**Options:**
- `--json`: Output as JSON for scripting

**Example:**
```bash
maya analytics overview
maya analytics overview --json
```

### 2. Subjects (`maya analytics subjects`)
Shows detailed breakdown by subject:
- Total problems per subject
- Difficulty distribution per subject
- Chapter count per subject
- Derived problems per subject

**Options:**
- `--detailed`: Show chapter names instead of just count
- `--json`: Output as JSON

**Example:**
```bash
maya analytics subjects
maya analytics subjects --detailed
```

### 3. Topics (`maya analytics topics`)
Shows most common topics across problems:
- Topic frequency
- Which subjects use each topic

**Options:**
- `--subject [physics|math|biology]`: Filter by subject
- `--min-count INTEGER`: Minimum problem count to show (default: 1)
- `--limit INTEGER`: Maximum topics to show (default: 20)
- `--json`: Output as JSON

**Example:**
```bash
maya analytics topics
maya analytics topics --subject physics
maya analytics topics --limit 5 --min-count 2
```

### 4. Difficulty (`maya analytics difficulty`)
Shows difficulty distribution:
- Easy/Medium/Hard problem counts
- Problems without difficulty assigned

**Options:**
- `--json`: Output as JSON

**Example:**
```bash
maya analytics difficulty
```

### 5. Variants (`maya analytics variants`)
Shows problem variant relationships:
- Total variants count
- Problems with variants
- Variant relationship types

**Options:**
- `--json`: Output as JSON

**Example:**
```bash
maya analytics variants
```

## 🛠️ Tool Command (Programmatic Access)

For scripting and automation, use the tool command:

```bash
echo '{"type": "overview"}' | maya tool get_statistics --json
```

### Tool Payload Options

**Overview:**
```json
{"type": "overview"}
```

**Subjects (detailed):**
```json
{"type": "subjects", "detailed": true}
```

**Topics (filtered):**
```json
{
  "type": "topics",
  "subject": "physics",
  "limit": 10,
  "min_count": 2
}
```

**Difficulty:**
```json
{"type": "difficulty"}
```

**Variants:**
```json
{"type": "variants"}
```

## 💬 Chat Integration

Maya's chat agent can answer natural language questions about your database:

```bash
maya chat
```

**Example questions:**
- "How many problems do I have?"
- "Show me statistics by subject"
- "What are the most common physics topics?"
- "How are my problems distributed by difficulty?"
- "Do I have any problem variants?"
- "Give me a detailed breakdown of my math problems"

The chat agent automatically uses the `get_statistics` tool to provide accurate answers.

## 📈 Example Outputs

### Overview Output
```
📊 Maya Database Overview

     General Statistics          By Subject        By Difficulty   
┏━━━━━━━━━━━━━━━━━━┳━━━━━━━┓ ┏━━━━━━━━━┳━━━━━━━┓ ┏━━━━━━━━┳━━━━━━━┓
┃ Metric           ┃ Count ┃ ┃ Subject ┃ Count ┃ ┃ Level  ┃ Count ┃
┡━━━━━━━━━━━━━━━━━━╇━━━━━━━┩ ┡━━━━━━━━━╇━━━━━━━┩ ┡━━━━━━━━╇━━━━━━━┩
│ Total Problems   │   150 │ │ Physics │    80 │ │ Easy   │    45 │
│ Derived Problems │   320 │ │ Math    │    70 │ │ Medium │    75 │
│ Problem Variants │    25 │ └─────────┴───────┘ │ Hard   │    30 │
└──────────────────┴───────┘                     └────────┴───────┘
```

### JSON Output
```json
{
  "status": "ok",
  "type": "overview",
  "data": {
    "total_problems": 150,
    "subjects": {
      "physics": 80,
      "math": 70
    },
    "derived_problems": 320,
    "variants": 25
  }
}
```

## 🔧 Integration Examples

### Bash Script
```bash
#!/bin/bash
# Check if database has enough problems
TOTAL=$(maya analytics overview --json | jq '.data.total_problems')
if [ "$TOTAL" -lt 100 ]; then
    echo "Need more problems: only $TOTAL found"
    exit 1
fi
```

### Python Script
```python
import subprocess
import json

# Get statistics
result = subprocess.run([
    'maya', 'tool', 'get_statistics', '--json'
], input='{"type": "overview"}', text=True, capture_output=True)

data = json.loads(result.stdout)
total = data['data']['total_problems']
print(f"Database has {total} problems")
```

## 📋 Summary

| Command | Purpose | Key Options |
|---------|---------|-------------|
| `maya analytics overview` | General stats | `--json` |
| `maya analytics subjects` | Subject breakdown | `--detailed`, `--json` |
| `maya analytics topics` | Topic analysis | `--subject`, `--limit`, `--json` |
| `maya analytics difficulty` | Difficulty distribution | `--json` |
| `maya analytics variants` | Variant relationships | `--json` |
| `maya tool get_statistics` | Programmatic access | `--json`, `--input` |
| `maya chat` | Natural language queries | Interactive |

All commands support `--json` for machine-readable output, making them perfect for automation and scripting.