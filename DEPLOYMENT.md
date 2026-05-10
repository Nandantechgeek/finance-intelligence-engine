# Deployment Guide - CrewAI AMP

This project is prepared for deployment to CrewAI Automation Platform (AMP).

## Local Development

### Quick Start

```bash
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Run with default topic
uv run kickoff

# Run with custom topic
uv run kickoff --topic "AI sector analysis"

# Run with specific company
uv run kickoff --topic "TSLA"
```

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Required: LLM API Key
OPENAI_API_KEY=sk-...

# Optional: Override LLM model
LLM_MODEL=openai/gpt-4o-mini

# Optional: Development settings
ENVIRONMENT=development
LOG_LEVEL=INFO
VERBOSE_MODE=true
```

### Ollama Local Mode

For local Ollama deployment:

```bash
# Ensure Ollama is running locally
ollama serve

# In .env:
LLM_MODEL=ollama/llama2
OPENAI_API_KEY=dummy  # Can be any value for Ollama
```

## AMP Cloud Deployment

### Prerequisites

1. GitHub repository with this code
2. `uv.lock` file committed (run `uv lock`)
3. `.env` with required API keys (handled by AMP secrets)
4. `pyproject.toml` with `[tool.crewai]` section configured

### Configuration for AMP

AMP automatically sets `CREWAI_AMP=true` in the environment.

In AMP environment:
- **PRESERVE_REPORT_TIMESTAMPS** is automatically set to `false`
- **OUTPUT_DIR** defaults to `outputs/` (AMP manages storage)
- **Markdown outputs** are deterministic and stored persistently

### Deploy to AMP

#### Via CLI

```bash
# Authenticate
crewai login

# Create deployment (auto-detects from GitHub)
crewai deploy create

# Monitor deployment
crewai deploy status
crewai deploy logs

# Update code
crewai deploy push

# List deployments
crewai deploy list
```

#### Via Web Dashboard

1. Go to https://app.crewai.com
2. Connect GitHub repository
3. Select this project
4. Configure environment variables:
   - `OPENAI_API_KEY` (or `ANTHROPIC_API_KEY`, etc.)
   - Optional: `LLM_MODEL`, `ENVIRONMENT`, etc.
5. Click Deploy

### Environment Variables in AMP

Set these in the AMP dashboard or via API:

```
OPENAI_API_KEY=sk-...
LLM_MODEL=openai/gpt-4o
ENVIRONMENT=production
LOG_LEVEL=INFO
DEFAULT_TOPIC=AI sector analysis
CONFIDENCE_THRESHOLD=0.6
```

### AMP REST API

Once deployed, access via REST API:

```bash
# List input parameters
GET /inputs

# Trigger execution
POST /kickoff
Body: {
  "topic": "Latest AI developments"
}

# Check execution status
GET /status/{execution_id}

# Get results
GET /results/{execution_id}
```

## Configuration Reference

### Environment Variables

| Variable | Default | AMP Default | Purpose |
|----------|---------|-------------|---------|
| `CREWAI_AMP` | false | true | Auto-detected AMP mode |
| `ENVIRONMENT` | development | production | Deployment environment |
| `LLM_MODEL` | openai/gpt-4o-mini | (inherited) | AI model to use |
| `LLM_TEMPERATURE` | 0.7 | (inherited) | Model creativity (0-1) |
| `LLM_MAX_TOKENS` | 2000 | (inherited) | Max response length |
| `DEFAULT_TOPIC` | (long) | (inherited) | Fallback topic |
| `OUTPUT_DIR` | outputs | outputs | Report storage |
| `PRESERVE_REPORT_TIMESTAMPS` | true | false | Use timestamped filenames |
| `LOG_LEVEL` | INFO | INFO | Logging verbosity |
| `VERBOSE_MODE` | true | true | Enable detailed output |
| `CONFIDENCE_THRESHOLD` | 0.6 | 0.6 | Validation threshold |
| `MIN_SECTION_LENGTH` | 5 | 5 | Min section size |

### Supported LLM Models

**OpenAI:**
- `openai/gpt-4o` (recommended)
- `openai/gpt-4o-mini` (faster)
- `openai/gpt-4-turbo`

**Anthropic:**
- `anthropic/claude-opus-4-1`
- `anthropic/claude-sonnet-4-20250514`

**Groq (Free, Fast):**
- `groq/llama-3.3-70b-versatile`
- `groq/mixtral-8x7b-32768`

**Ollama (Local):**
- `ollama/llama2`
- `ollama/mistral`

## Troubleshooting

### Local Development Issues

**Import errors:**
```bash
# Reinstall dependencies
uv sync
uv pip install -e .
```

**Config not loading:**
- Ensure `.env` file exists in project root
- Verify environment variables are set: `echo $env:OPENAI_API_KEY`

**Ollama connection:**
- Ensure Ollama is running: `ollama serve`
- Check Ollama address: typically `http://localhost:11434`

### AMP Deployment Issues

**Deployment fails:**
- Check `uv.lock` is committed
- Verify `pyproject.toml` has `[tool.crewai]` section
- Ensure all API keys are set in AMP secrets

**Execution timeouts:**
- Increase `LLM_MAX_TOKENS` if reports are truncated
- Use faster model: `openai/gpt-4o-mini` or `groq/llama-3.3-70b-versatile`

**Low confidence warnings:**
- Increase `CONFIDENCE_THRESHOLD` if too sensitive
- Review agent prompts in `tasks.yaml`

## Monitoring & Observability

### Local Logging

```python
import logging
logger = logging.getLogger(__name__)

# View logs in console
# Set LOG_LEVEL=DEBUG for verbose output
```

### AMP Logging

View execution logs in AMP dashboard:
- Startup configuration
- Query classification
- Research execution
- Validation warnings
- Report generation
- Output location

### Report Access

**Local:** Reports saved to `outputs/` directory

**AMP:** Reports stored in AMP persistent storage, accessible via:
- Web dashboard (View Results)
- REST API (`GET /results/{execution_id}`)
- Export functionality in AMP

## Maintenance

### Updating Models

Edit `.env` or AMP dashboard:
```bash
LLM_MODEL=openai/gpt-4o-turbo  # Switch to newer model
```

### Adjusting Confidence Levels

```bash
CONFIDENCE_THRESHOLD=0.7  # Stricter validation
```

### Custom Topics

```bash
DEFAULT_TOPIC="Your custom default topic"
```

Or provide at runtime:
```bash
uv run kickoff --topic "Your topic"
```

## Next Steps

- Configure `.env` with your API keys
- Test locally: `uv run kickoff`
- Deploy to AMP: `crewai deploy create`
- Monitor via dashboard or API

For more info, see:
- [CrewAI Docs](https://docs.crewai.com)
- [AMP Documentation](https://app.crewai.com/docs)
- [Project README](README.md)
