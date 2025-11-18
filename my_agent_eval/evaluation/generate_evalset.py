#!/usr/bin/env python3
"""
Enhanced ADK Evaluation Generator with Tool Call Capture

Creates Google ADK evaluation files from question text files with full tool call support.
Tests questions against a running agent and captures complete conversation flow.
"""

import argparse
import json
import logging
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_CONFIG: Dict[str, Any] = {
    "agent_url": "http://localhost:8000/api/agents/run",
    "app_name": "simple_agent",
    "user_id": "user",
    "output_directory": "results",
    "adk_agent_directory": "..",
    "adk_config_file": "configs/config.json",
    "timeout": 30,
}


def create_unique_id() -> str:
    """Create unique identifier for conversations."""
    return f"e-{uuid.uuid4()}"


def build_conversation_pair_with_tools(question: str, answer: str, tool_events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build question-answer pair in ADK format with tool calls."""

    # Convert tool events to ADK invocation_events format
    invocation_events = []
    for event in tool_events:
        if event.get("content") and event["content"].get("parts"):
            for part in event["content"]["parts"]:
                if "function_call" in part or "function_response" in part:
                    # Remove the extra 'role' field from parts, keep only function_call/function_response
                    clean_part = {}
                    if "function_call" in part:
                        clean_part["function_call"] = part["function_call"]
                    elif "function_response" in part:
                        clean_part["function_response"] = part["function_response"]

                    invocation_events.append(
                        {
                            "author": event["author"],
                            "content": {"parts": [clean_part], "role": event["content"]["role"]},
                        }
                    )

    return {
        "invocation_id": create_unique_id(),
        "user_content": {"parts": [{"text": question}], "role": "user"},
        "final_response": {"parts": [{"text": answer}], "role": "model"},
        "intermediate_data": {"invocation_events": invocation_events} if invocation_events else {},
        "creation_timestamp": time.time(),
    }


def build_evalset(eval_id: str, conversations: List[Dict[str, Any]], app_name: str, user_id: str) -> Dict[str, Any]:
    """Build complete ADK evaluation set."""
    timestamp = time.time()

    eval_case = {
        "eval_id": f"case_{int(timestamp)}",
        "conversation": conversations,
        "session_input": {"app_name": app_name, "user_id": user_id},
        "creation_timestamp": timestamp,
    }

    return {"eval_set_id": eval_id, "name": eval_id, "eval_cases": [eval_case], "creation_timestamp": timestamp}


class ToolAwareEvaluationGenerator:
    """Generates ADK evaluation sets with complete tool call capture."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or DEFAULT_CONFIG
        self.agent_url: str = str(self.config["agent_url"])
        self.base_url = self.agent_url.replace("/api/agents/run", "")

    def check_backend(self) -> bool:
        """Check if agent backend is running."""
        try:
            requests.get(self.base_url, timeout=5)
            logger.info("✓ Backend server is running")
            return True
        except requests.RequestException:
            logger.warning("⚠ Backend server not accessible at %s", self.base_url)
            logger.info("Start backend with: python -m my_agent_eval.agent.server")
            return False

    def load_questions(self, file_path: str) -> List[str]:
        """Load questions from text file."""
        questions_file = Path(file_path)

        if not questions_file.exists():
            raise FileNotFoundError(f"Questions file not found: {file_path}")

        with open(questions_file, "r", encoding="utf-8") as f:
            questions = [line.strip() for line in f if line.strip()]

        if not questions:
            raise ValueError("No questions found in file")

        logger.info("Loaded %d questions from %s", len(questions), file_path)
        return questions

    def ask_agent_with_tools(self, question: str, session_id: str) -> tuple[str, List[Dict[str, Any]]]:
        """Send question to agent and get response with tool calls."""
        try:
            response = requests.post(
                self.agent_url,
                json={
                    "message": question,
                    "app_name": str(self.config["app_name"]),
                    "session_id": session_id,
                    "include_events": True,  # Request full events for evalset generation
                },
                timeout=int(self.config["timeout"]),
            )

            if response.status_code == 200:
                result = response.json()
                messages = result.get("messages", [])
                full_events = result.get("full_events", [])

                if messages:
                    answer = str(messages[0].get("text", "No response"))
                    logger.info("✓ Q: %s... -> A: %s... [%d events]", question[:30], answer[:30], len(full_events))
                    return answer, full_events

            error_msg = f"HTTP {response.status_code}: {response.text}"
            logger.error("✗ Q: %s... -> %s", question[:30], error_msg)
            return f"Error: {error_msg}", []

        except Exception as e:
            logger.error("✗ Q: %s... -> Exception: %s", question[:30], e)
            return f"Error: {e}", []

    def generate_evalset(self, questions_file: str) -> str:
        """Generate evaluation set from questions file with tool calls."""
        # Check backend
        self.check_backend()

        # Load questions
        questions = self.load_questions(questions_file)
        logger.info("Testing %d questions with tool call capture...", len(questions))

        # Test questions and collect responses with tool calls
        conversations = []
        timestamp = int(time.time())

        for i, question in enumerate(questions, 1):
            session_id = f"eval_{timestamp}_{i}"
            answer, tool_events = self.ask_agent_with_tools(question, session_id)
            conversations.append(build_conversation_pair_with_tools(question, answer, tool_events))

        # Build evaluation set with question set name
        question_set_name = Path(questions_file).stem  # Get filename without extension
        eval_name = f"simple_agent_{question_set_name}_{timestamp}"
        evalset = build_evalset(eval_name, conversations, str(self.config["app_name"]), str(self.config["user_id"]))

        # Save to file
        output_dir = Path(str(self.config["output_directory"]))
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / f"{eval_name}.evalset.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(evalset, f, indent=2, ensure_ascii=False)

        logger.info("✓ Enhanced EvalSet saved: %s", output_file)
        logger.info("")
        logger.info("Run evaluation with:")
        logger.info("  Basic: adk eval %s %s", str(self.config["adk_agent_directory"]), output_file)
        logger.info(
            "  With config: adk eval %s %s --config_file_path %s",
            str(self.config["adk_agent_directory"]),
            output_file,
            str(self.config["adk_config_file"]),
        )

        return str(output_file)


def generate_evalset_from_questions(
    questions_file: str, base_url: str = "http://localhost:8000"
) -> str:
    """Legacy function wrapper for backward compatibility."""
    config = DEFAULT_CONFIG.copy()
    config["agent_url"] = f"{base_url}/api/agents/run"
    
    generator = ToolAwareEvaluationGenerator(config)
    return generator.generate_evalset(questions_file)


def main() -> int:
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Generate ADK evaluation sets with tool call support",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate_evalset.py questions/basic_questions.txt
  python generate_evalset.py questions/technical_questions.txt
        """,
    )

    parser.add_argument("questions_file", help="Path to questions file (one question per line)")
    args = parser.parse_args()

    try:
        generator = ToolAwareEvaluationGenerator()
        output_file = generator.generate_evalset(args.questions_file)
        logger.info("Success! Generated enhanced evalset: %s", output_file)

    except Exception as e:
        logger.error("Failed: %s", e)
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
