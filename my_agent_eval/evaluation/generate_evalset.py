#!/usr/bin/env python3
"""Generate ADK evalset from questions file."""

import argparse
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


def generate_evalset_from_questions(
    questions_file: str, base_url: str = "http://localhost:8000"
) -> str:
    """Generate evalset from questions file.

    Args:
        questions_file: Path to file containing questions (one per line)
        base_url: Base URL of the agent API

    Returns:
        Path to the generated evalset file

    Raises:
        FileNotFoundError: If questions file doesn't exist
        ValueError: If no questions found in file
        RuntimeError: If no successful responses received
    """
    # Read questions
    questions_path: Path = Path(questions_file)
    if not questions_path.exists():
        msg = f"Questions file not found: {questions_file}"
        raise FileNotFoundError(msg)

    with open(questions_path, encoding="utf-8") as f:
        questions: list[str] = [line.strip() for line in f if line.strip()]

    if not questions:
        msg = "No questions found in file"
        raise ValueError(msg)

    logging.info(f"Found {len(questions)} questions in {questions_file}")

    # Generate evalset
    timestamp: str = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    evalset_name: str = f"{questions_path.stem}_{timestamp}"

    eval_cases: list[dict[str, Any]] = []

    for i, question in enumerate(questions, 1):
        logging.info(f"Processing question {i}/{len(questions)}: {question[:50]}...")

        try:
            # Post question to agent
            response: requests.Response = requests.post(
                f"{base_url}/api/agents/run",
                json={
                    "app_name": "simple_agent",
                    "message": question,
                    "session_id": f"eval_{i}",
                    "streaming": False,
                },
                timeout=30,
            )

            if response.status_code == 200:
                agent_response: str = response.json().get("response", "")

                eval_case: dict[str, Any] = {
                    "eval_id": f"question_{i}",
                    "conversation": [
                        {
                            "invocation_id": str(uuid.uuid4()),
                            "user_content": {
                                "parts": [{"text": question}],
                                "role": "user",
                            },
                            "final_response": {
                                "parts": [{"text": agent_response}],
                                "role": "model",
                            },
                            "intermediate_data": {
                                "tool_uses": [],
                                "intermediate_responses": [],
                            },
                        }
                    ],
                    "session_input": {
                        "app_name": "simple_agent",
                        "user_id": "eval_user",
                        "state": {},
                    },
                }
                eval_cases.append(eval_case)
                logging.info(f"  Success: {agent_response[:100]}...")
            else:
                logging.warning(f"  Error: HTTP {response.status_code}")

        except requests.exceptions.RequestException as e:
            logging.warning(f"  Request failed: {e}")
            continue

    if not eval_cases:
        msg = "No successful responses received from agent"
        raise RuntimeError(msg)

    # Create evalset
    evalset: dict[str, Any] = {
        "eval_set_id": evalset_name,
        "name": f"Evaluation set from {questions_path.name}",
        "description": f"Generated from questions in {questions_file}",
        "eval_cases": eval_cases,
    }

    # Save evalset
    results_dir: Path = Path("evaluation/results")
    results_dir.mkdir(exist_ok=True)

    output_file: Path = results_dir / f"{evalset_name}.evalset.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(evalset, f, indent=2)

    logging.info(f"\nGenerated evalset: {output_file}")
    logging.info(f"   Cases: {len(eval_cases)}")
    return str(output_file)


def main() -> int:
    """Main function for CLI execution.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Generate ADK evalset from questions file"
    )
    parser.add_argument(
        "questions_file", help="Path to questions file (one question per line)"
    )
    parser.add_argument(
        "--base_url",
        default="http://localhost:8000",
        help="Agent base URL (default: http://localhost:8000)",
    )

    args: argparse.Namespace = parser.parse_args()

    try:
        generate_evalset_from_questions(args.questions_file, args.base_url)
    except Exception as e:
        logging.error(f"Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
