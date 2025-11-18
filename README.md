# Enhanced ADK Agent Evaluation Platform

Professional automated evaluation pipeline for Google ADK agents with **advanced tool call capture** and comprehensive testing capabilities.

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

# Response format:
{
  "messages": [
    {
      "text": "Hello! How can I help you today?",
      "session_id": "test123"
    }
  ]
}
```

### 4. Run Complete End-to-End Evaluation

**Step 1: Generate Enhanced Evalset**
```bash
cd my_agent_eval/evaluation
python3 generate_evalset.py questions/basic_questions.txt
```

**Step 2: Run ADK Evaluation** 
```bash
cd my_agent_eval
source .venv/bin/activate
python3 evaluation/run_evaluation.py --evalset evaluation/results/[generated-file].evalset.json
```

**Expected Results:**
```
✅ Tests passed: 1
✅ Tests failed: 0  
✅ Evaluation completed successfully!
```

## What This Demonstrates

- **Production-Ready ADK Agent**: Professional implementation with full type hints
- **Enhanced Tool Call Capture**: Complete event trajectory recording for comprehensive evaluation
- **Dual-Mode API**: Clean responses for users, detailed events for evalset generation
- **Automated Testing**: Replace manual verification with ADK evaluation pipeline  
- **REST API Integration**: Programmatic access for complex workflows
- **Zero-Setup Evaluation**: From questions to pass/fail results automatically

## Documentation

For detailed setup instructions, API documentation, and troubleshooting, see the comprehensive guide in `my_agent_eval/README`.

## Key Features

✅ **Enhanced Tool Call Capture**: Complete function call/response trajectory recording  
✅ **Dual-Mode API**: Clean user responses + detailed events for evaluation  
✅ **Professional codebase**: Complete type annotations and enterprise patterns  
✅ **Backward Compatible**: Existing APIs unchanged, new features opt-in  
✅ **Automated evaluation pipeline**: Perfect tool trajectory evaluation scores  
✅ **REST API for programmatic access**: Full integration capabilities  
✅ **Dev container ready environment**: Zero-setup development

## 🚀 Enhanced Features

### **Advanced Evalset Generation**
- **Tool Call Awareness**: Captures complete function call chains and responses
- **ADK-Compliant Format**: Proper `invocation_events` structure for evaluation
- **Conditional Event Capture**: Full events only when requested (`include_events: true`)
- **Visual Progress Logging**: Real-time feedback with emoji indicators

### **Optimized Backend API**
- **Enhanced Models**: `AgentRunRequest` with `include_events` flag
- **Event Capture System**: Complete tool trajectory recording
- **Selective Response**: Clean for users, detailed for evaluation
- **Production Logging**: Configurable verbosity levels