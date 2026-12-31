# ADK Agent Evaluation

Turn a text file of questions into a pass or fail test for a [Google ADK](https://github.com/google/adk-python) agent.

You change a prompt or a model. Did the agent get worse? This demo gives you a repeatable check.

```text
questions.txt  →  ask the agent  →  save its answers  →  ask again later  →  compare  →  pass or fail
```

## How it works

1. You write one question per line.
2. `generate_evalset.py` asks your running agent each question. It saves the answers and tool calls as an ADK evalset.
3. `run_evaluation.py` runs `adk eval`. ADK asks the questions again and compares the new answers with the saved answers.

The saved answers come from your own agent. Read them before you trust them. A wrong answer in the evalset becomes the expected answer.

## Setup

You need [uv](https://docs.astral.sh/uv/) and an Azure OpenAI deployment.

```bash
git clone https://github.com/dineshkrishna9999/adk-agent-evaluation
cd adk-agent-evaluation/my_agent_eval
uv sync
cp .env.example .env   # add your Azure OpenAI details
```

## Run it

Start the agent in one terminal:

```bash
uv run backend
```

Use a second terminal, also in `my_agent_eval`, for the next steps.

Save the expected answers:

```bash
(cd evaluation && uv run python generate_evalset.py questions/basic_questions.txt)
```

Run the evaluation. It uses the newest evalset:

```bash
uv run python evaluation/run_evaluation.py --detailed
```

The summary looks like this:

```text
Eval Run Summary
  Tests passed: 1
  Tests failed: 0

Metric: response_match_score, Status: PASSED, Score: 1.0, Threshold: 0.5
```

All questions in one file make one test, so three questions show as one passed test.

## Make it yours

| To change | Edit |
| --- | --- |
| The questions | `evaluation/questions/basic_questions.txt` |
| The agent | `agent/simple_agent.py` |
| The pass mark | `evaluation/configs/config.json` |

The default check compares the words in the two answers. It does not judge meaning.

The demo agent has no tools. If you add tools, the evalset also saves the tool calls. To score them, add this metric to `config.json`:

```json
{
  "criteria": {
    "response_match_score": 0.5,
    "tool_trajectory_avg_score": 1.0
  }
}
```

## Call the agent directly

```bash
curl -X POST http://localhost:8000/api/agents/run \
  -H "Content-Type: application/json" \
  -d '{"app_name": "simple_agent", "message": "Hello!", "session_id": "test123"}'
```

Add `"include_events": true` to see every event, which includes tool calls.

## License

MIT. See [LICENSE](LICENSE).
