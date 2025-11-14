# ADK Agent Evaluation Demo

Complete automated evaluation pipeline for Google ADK agents.

## Project Structure

```
/workspaces/adk-agent-evaluation/
├── README.md                    # This file - project overview
└── my_agent_eval/              # Main demo implementation
    ├── README                  # Detailed setup and usage guide
    ├── pyproject.toml         # Dependencies and project config
    ├── .env                   # Azure OpenAI configuration
    ├── .env.example          # Template for environment setup
    └── agent/                # Core agent implementation
        ├── __init__.py       # Interactive chat interface
        ├── simple_agent.py   # ADK agent with Azure OpenAI
        ├── server.py         # FastAPI REST API server
        └── evaluation/       # Automated evaluation pipeline
            ├── generate_evalset.py    # Convert questions to evalsets
            ├── run_evaluation.py     # ADK evaluation runner
            └── questions/            # Test question datasets
                └── basic_questions.txt
```

## Development Environment

This project is designed to run in a **dev container** with all dependencies pre-configured:
- Python 3.12+ with uv package manager
- Google ADK evaluation tools
- Azure OpenAI integration
- FastAPI and testing utilities

## Quick Start

### 1. Setup
```bash
cd my_agent_eval
cp .env.example .env
# Edit .env with your Azure OpenAI credentials
```

### 2. Run the Agent
```bash
# Install dependencies and start server
uv sync
uv run backend
```

The agent will be available at http://localhost:8000

### 3. Test the Agent

**REST API:**
```bash
curl -X POST http://localhost:8000/api/agents/run \
  -H "Content-Type: application/json" \
  -d '{"app_name":"simple_agent","message":"Hello!","session_id":"test123"}'
```

### 4. Run Automated Evaluation
```bash
# Generate evaluation dataset
uv run python evaluation/generate_evalset.py evaluation/questions/basic_questions.txt

# Run ADK evaluation
uv run python evaluation/run_evaluation.py
```

## What This Demonstrates

- **Production-Ready ADK Agent**: Professional implementation with full type hints
- **Automated Testing**: Replace manual verification with ADK evaluation pipeline  
- **REST API Integration**: Programmatic access for complex workflows
- **Zero-Setup Evaluation**: From questions to pass/fail results automatically

## Documentation

For detailed setup instructions, API documentation, and troubleshooting, see the comprehensive guide in `my_agent_eval/README`.

## Key Features

✅ Professional codebase with complete type annotations  
✅ Simplified configuration management  
✅ Automated evaluation pipeline  
✅ REST API for programmatic access  
✅ Dev container ready environment