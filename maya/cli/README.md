# Maya CLI - Modular Command Structure

The Maya CLI has been refactored into a modular structure with enhanced status tracking, real-time progress reporting, and chat-style AI interactions.

## Architecture

### Command Structure

```
maya/
├── cli/
│   ├── commands/           # Modular command groups
│   │   ├── database.py     # Database management
│   │   ├── ingestion.py    # Problem ingestion
│   │   ├── generation.py   # Problem generation
│   │   ├── pipeline.py     # Pipeline processing
│   │   └── status.py       # Status monitoring
│   ├── chat_integration.py # Real-time progress display
│   └── main.py            # Modular CLI entry point
```

### Key Features

1. **Modular Commands**: Each major functionality is in its own module
2. **Status Tracking**: Real-time status with persistent state
3. **Chat Integration**: AI interaction display with progress
4. **Rich UI**: Beautiful terminal interfaces with progress bars
5. **Backwards Compatibility**: Legacy CLI still available

## Command Groups

### Database Commands

```bash
maya database init          # Initialize database
maya database status        # Show database status
```

### Ingestion Commands

```bash
maya ingest image file.png                    # Ingest single image
maya ingest pair file.png file.tex           # Ingest image + LaTeX
maya ingest tex file.tex                     # Ingest LaTeX only
maya ingest batch --image-dir ./images       # Batch ingestion
```

### Generation Commands

```bash
maya generate derived PROB_ID --to mcq_single    # Generate derived problem
maya generate batch PROB1 PROB2 --types mcq integer  # Batch generation
```

### Pipeline Commands

```bash
maya pipeline discover ./data                 # Discover files
maya pipeline process --stage all            # Process discovered files
maya pipeline resume                         # Resume interrupted processing
maya pipeline range ./data --start 1 --end 10  # Process numbered files
```

### Status Commands

```bash
maya status show                             # Show current status
maya status show --watch                     # Watch status in real-time
maya status pipeline                         # Detailed pipeline status
maya status clear                           # Clear status data
maya status export status.json              # Export status data
```

## Chat Mode

Enable chat-style interactions with `--chat-mode`:

```bash
maya --chat-mode ingest image problem.png
maya --chat-mode pipeline process --stage all
```

Chat mode provides:
- 🤖 AI interaction display
- 📊 Real-time progress bars
- ✅ Success/failure indicators
- 🔋 Token usage tracking
- 📋 File processing status

## Status Tracking

The CLI maintains persistent status in `.maya_status.json`:

```json
{
  "pipeline": {
    "stage": "processing",
    "current": 5,
    "total": 10,
    "current_file": "problem_5.png",
    "progress": 50.0
  },
  "ingestion": {
    "images_found": 25,
    "tex_found": 15,
    "processed": 30,
    "failed": 2
  },
  "chat_activity": [
    {
      "model": "gpt-4o-mini",
      "tokens": 150,
      "operation": "classify",
      "file": "problem_1.png",
      "timestamp": "2024-01-15 10:30:00"
    }
  ]
}
```

## Real-time Progress

### Live Status Display

```bash
maya status show --watch
```

Shows a live-updating dashboard with:
- Current pipeline stage and progress
- File processing statistics
- Recent AI activity
- Token usage tracking

### Chat-style Progress

```bash
maya --chat-mode ingest batch --image-dir ./problems
```

Displays:
```
🚀 Batch Ingestion Starting
📊 Found 25 files to process

🤖 AI Assistant (gpt-4o-mini)
📁 Processing: problem_1.png
💭 🔍 Analyzing image to determine subject, chapter, and difficulty...

✅ AI Response received!
📚 Subject: physics
📖 Chapter: Mechanics
⭐ Difficulty: 2
🎯 Type: mcq_single
🔋 Tokens used: 150

✅ problem_1.png → phy_abc123

⚙️ Processing Stage
📊 Progress: 1/25 (4.0%)
📄 Current: problem_2.png
```

## Migration from Legacy CLI

The legacy CLI is still available for backwards compatibility:

```bash
# Legacy commands still work
maya add --subject physics --file problem.tex
maya ingest --image-template "Problem_{n}.png" --range 1 5

# New modular commands
maya ingest image problem.png
maya pipeline range ./data --start 1 --end 5
```

## Configuration

### Global Options

- `--verbose, -v`: Enable verbose output
- `--chat-mode`: Enable chat-style interactions

### Environment Variables

- `MAYA_DB_PATH`: Database file path
- `MAYA_STATUS_FILE`: Status tracking file path
- `MAYA_CHAT_LOG`: Chat interaction log file

## Examples

### Complete Workflow

```bash
# 1. Initialize database
maya database init

# 2. Discover files in a directory
maya pipeline discover ./problems --file-type both

# 3. Process all discovered files with chat mode
maya --chat-mode pipeline process --stage all

# 4. Monitor progress in real-time (separate terminal)
maya status show --watch

# 5. Generate variants for processed problems
maya generate batch $(maya status export - | jq -r '.processed_problems[]') --types mcq_single integer

# 6. Check final status
maya status show --detailed
```

### Batch Processing with Templates

```bash
# Process numbered files (Problem_1.png, Problem_2.png, etc.)
maya --chat-mode pipeline range ./data \
  --image-template "Problem_{n}.png" \
  --tex-template "solutions/sol_{n}.tex" \
  --start 1 --end 50 \
  --auto-process
```

### Resume Interrupted Processing

```bash
# If processing was interrupted, resume from where it left off
maya pipeline resume

# Or check what needs to be resumed
maya status pipeline
```

## Testing

Run the modular CLI tests:

```bash
pytest tests/cli/test_modular_cli.py -v
pytest tests/cli/test_status_tracking.py -v
```

## Development

### Adding New Commands

1. Create a new module in `maya/cli/commands/`
2. Define command group with `@click.group()`
3. Add registration function
4. Import and register in `maya/cli/commands/__init__.py`
5. Update `main.py` to register the commands

### Status Integration

Use the global status tracker in your commands:

```python
from maya.cli.commands.status import get_status_tracker

def my_command():
    tracker = get_status_tracker()
    tracker.update_pipeline_status("my_stage", 1, 10, "file.png")
    tracker.update_chat_activity("gpt-4o-mini", 150, "my_operation")
```

### Chat Integration

Use chat display functions:

```python
from maya.cli.chat_integration import show_ai_thinking, show_ai_result

def process_with_ai():
    show_ai_thinking("gpt-4o-mini", "classify", "image.png")
    # ... AI processing ...
    show_ai_result({"subject": "physics"}, 150)
```