# Ingest Command Consolidation Plan

## Current State Analysis

### `maya ingest` (Deprecated)
- **Features**: AI classification, image transcription, interactive mode, rich progress
- **Workflow**: Image → AI Analysis → LaTeX Generation → Git Storage
- **Status**: Marked as deprecated, shows warnings

### `maya local ingest` (Current)
- **Features**: Basic file scanning, simple metadata, Git storage
- **Workflow**: Files → Basic Processing → Git Storage  
- **Status**: Recommended approach, but limited functionality

## Problem Statement

Users lose significant functionality when migrating from `maya ingest` to `maya local ingest`:
- ❌ No AI-powered image classification
- ❌ No image-to-LaTeX transcription
- ❌ No interactive confirmation
- ❌ No rich progress reporting
- ❌ No automatic variant generation

## Proposed Solution: Enhanced `maya local ingest`

### **Phase 1: Feature Migration**
Move all `maya ingest` functionality into `maya local ingest` with optional flags:

```bash
# Basic mode (current behavior)
maya local ingest

# AI-powered mode (migrated from maya ingest)
maya local ingest --ai-classify --ai-transcribe --interactive

# Specific workflows
maya local ingest image.png --ai-transcribe
maya local ingest *.tex --extract-metadata  
maya local ingest --batch-dir ./problems --ai-classify
```

### **Phase 2: Command Structure**

#### **New `maya local ingest` Options:**
```bash
maya local ingest [FILES/DIRECTORIES] [OPTIONS]

# File Selection
--recursive, -r              # Scan subdirectories
--image-pattern PATTERN      # Image file patterns (*.png,*.jpg)
--tex-pattern PATTERN        # LaTeX file patterns (*.tex)
--include PATTERN            # Include files matching pattern
--exclude PATTERN            # Exclude files matching pattern

# Processing Modes
--basic                      # Basic processing (current behavior)
--ai-classify                # Enable AI classification
--ai-transcribe              # Enable image transcription
--extract-metadata           # Extract LaTeX metadata
--interactive                # Interactive confirmations

# AI Configuration
--model MODEL                # LLM model for AI operations
--classification-effort EFFORT  # Reasoning effort for classification
--transcription-effort EFFORT   # Reasoning effort for transcription

# Output Options
--subject SUBJECT            # Default subject
--chapter CHAPTER            # Default chapter
--difficulty LEVEL           # Default difficulty (1-3)
--auto-variants              # Generate variants automatically
--auto-commit                # Auto-commit to Git

# UI Options
--chat-mode                  # Rich progress reporting
--quiet, -q                  # Minimal output
--verbose, -v                # Detailed output
```

#### **Workflow Examples:**
```bash
# Basic file ingestion (current behavior)
maya local ingest --basic

# AI-powered image processing
maya local ingest images/ --ai-classify --ai-transcribe --interactive

# LaTeX batch processing
maya local ingest tex_files/ --extract-metadata --auto-commit

# Mixed content with AI
maya local ingest --recursive --ai-classify --chat-mode

# Quick setup for new repository
maya local ingest --ai-classify --ai-transcribe --auto-variants --auto-commit
```

### **Phase 3: Remove Deprecated Commands**

After enhanced `maya local ingest` is stable:

1. **Remove `maya ingest` command group entirely**
2. **Update all documentation and examples**
3. **Update CLI help and main command list**
4. **Clean up unused code in `maya/cli/commands/ingestion.py`**

### **Implementation Steps**

#### **Step 1: Enhance `maya local ingest`**
```python
@local.command()
@click.argument("paths", nargs=-1, type=click.Path(exists=True, path_type=Path))
@click.option("--recursive", "-r", is_flag=True, help="Scan subdirectories")
@click.option("--basic", is_flag=True, help="Basic processing mode (current behavior)")
@click.option("--ai-classify", is_flag=True, help="Enable AI classification")
@click.option("--ai-transcribe", is_flag=True, help="Enable image transcription")
@click.option("--interactive", is_flag=True, help="Interactive confirmations")
@click.option("--chat-mode", is_flag=True, help="Rich progress reporting")
# ... more options
def ingest(paths, recursive, basic, ai_classify, ai_transcribe, interactive, chat_mode, **kwargs):
    """Enhanced problem ingestion with AI-powered processing."""
    
    # Determine processing mode
    if ai_classify or ai_transcribe or interactive:
        # Use enhanced GitBasedIngestionWorkflow
        workflow = GitBasedIngestionWorkflow(Path.cwd())
        # Implement AI-powered processing
    else:
        # Use current basic processing
        # Current implementation
```

#### **Step 2: Migrate Core Functionality**
- Move `GitBasedIngestionWorkflow` methods to enhanced local ingest
- Integrate AI classification and transcription
- Add rich progress reporting
- Implement interactive mode

#### **Step 3: Update Registration**
```python
# In maya/cli/main.py - remove ingest registration
# register_ingestion_commands(cli)  # Remove this line

# Enhanced local ingest now handles all functionality
```

#### **Step 4: Clean Up**
- Delete `maya/cli/commands/ingestion.py`
- Remove ingestion imports from main CLI
- Update documentation and examples

### **Benefits of This Approach**

✅ **Unified Command**: Single `maya local ingest` with all features  
✅ **Backward Compatibility**: `--basic` flag preserves current behavior  
✅ **Feature Preservation**: All AI-powered features available  
✅ **Cleaner CLI**: Removes deprecated command group entirely  
✅ **Better UX**: Clear progression from basic to advanced features  
✅ **Git-Native**: All functionality built around Git workflow  

### **Migration Guide for Users**

```bash
# Old → New
maya ingest image file.png                    → maya local ingest file.png --ai-transcribe
maya ingest pair img.png tex.tex              → maya local ingest img.png tex.tex --ai-classify  
maya ingest batch --image-dir ./imgs          → maya local ingest ./imgs --ai-classify --recursive
maya ingest tex file.tex --interactive        → maya local ingest file.tex --interactive --extract-metadata

# Enhanced workflows
maya local ingest --ai-classify --ai-transcribe --interactive --chat-mode  # Full AI mode
maya local ingest --basic --auto-commit                                    # Simple mode
```

### **Timeline**

1. **Week 1**: Enhance `maya local ingest` with AI features
2. **Week 2**: Test and validate all workflows  
3. **Week 3**: Update documentation and examples
4. **Week 4**: Remove deprecated `maya ingest` commands
5. **Week 5**: Final cleanup and testing

This approach provides a smooth migration path while significantly improving the user experience and reducing command redundancy.