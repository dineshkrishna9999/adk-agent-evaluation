#!/usr/bin/env python3
"""Run ADK evaluation with automated evalset detection."""

import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


def load_environment() -> None:
    """Load environment variables from .env file if it exists."""
    logger = logging.getLogger(__name__)
    if load_dotenv is None:
        logger.warning(
            "python-dotenv not installed. Install with: pip install python-dotenv"
        )
        return

    env_file: Path = Path(__file__).parent.parent / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        logger.info(f"Loaded environment from {env_file}")
    else:
        logger.info(f"No .env file found at {env_file}")


def find_latest_evalset(evalset_dir: str) -> Optional[str]:
    """Find the most recent evalset file.

    Args:
        evalset_dir: Directory to search for evalset files

    Returns:
        Path to the latest evalset file, or None if not found
    """
    logger = logging.getLogger(__name__)
    evalset_path: Path = Path(evalset_dir)

    if not evalset_path.exists():
        logger.error(f"Directory not found: {evalset_dir}")
        return None

    evalset_files: list[Path] = list(evalset_path.glob("*.evalset.json"))

    if not evalset_files:
        logger.error(f"No .evalset.json files found in {evalset_dir}")
        logger.info("Generate an evalset first with:")
        logger.info(
            "  python evaluation/generate_evalset.py evaluation/questions/basic_questions.txt"
        )
        return None

    latest_file: Path = max(evalset_files, key=lambda x: x.stat().st_mtime)
    return str(latest_file)


def check_adk_installation() -> bool:
    """Check if ADK is properly installed.

    Returns:
        True if ADK is installed and working, False otherwise
    """
    logger = logging.getLogger(__name__)
    try:
        result: subprocess.CompletedProcess[str] = subprocess.run(
            ["/usr/local/bin/python3", "-m", "google.adk", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if result.returncode == 0:
            logger.info(f"ADK installed: {result.stdout.strip()}")
            return True

        logger.warning(f"ADK command failed: {result.stderr}")
        return False
    except FileNotFoundError:
        logger.error("ADK command not found. Install with: pip install google-adk")
        return False
    except subprocess.TimeoutExpired:
        logger.error("ADK command timed out")
        return False


def run_adk_evaluation(
    agent_dir: str,
    evalset_file: str,
    config_file: str,
    working_dir: str,
    detailed: bool = False,
) -> int:
    """Run ADK evaluation with the specified parameters.

    Args:
        agent_dir: Path to the agent directory
        evalset_file: Path to the evalset JSON file
        config_file: Path to the evaluation config file
        working_dir: Working directory for execution
        detailed: Whether to print detailed results

    Returns:
        Exit code from the evaluation command
    """
    logger = logging.getLogger(__name__)

    # Build the command
    cmd: list[str] = [
        "adk",
        "eval",
        agent_dir,
        evalset_file,
        "--config_file_path",
        config_file,
    ]

    if detailed:
        cmd.append("--print_detailed_results")

    logger.info("Starting ADK evaluation...")
    logger.info(f"   Agent: {agent_dir}")
    logger.info(f"   Evalset: {evalset_file}")
    logger.info(f"   Config: {config_file}")
    logger.info(f"   Command: {' '.join(cmd)}")

    try:
        # Change to working directory and run the command
        result: subprocess.CompletedProcess[str] = subprocess.run(
            cmd,
            cwd=working_dir,
            check=False,
            text=True,
            env=dict(os.environ),  # Pass through all environment variables
        )

        if result.returncode == 0:
            logger.info("Evaluation completed successfully!")
        else:
            logger.error(f"Evaluation failed with exit code: {result.returncode}")

            # Provide helpful error messages
            if result.returncode == 1:
                logger.error("Common issues:")
                logger.error("  - Check that Azure OpenAI credentials are set in .env")
                logger.error("  - Ensure the agent directory path is correct")
                logger.error("  - Verify the evalset file is valid JSON")

        return result.returncode

    except FileNotFoundError:
        logger.exception(
            "'adk' command not found. Install with: pip install google-adk"
        )
        return 1
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        return 1


def main() -> int:
    """Main function with CLI argument parsing.

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    # Load environment first
    load_environment()

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    logger = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(
        description="Run automated ADK evaluation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with latest evalset file (automatic detection)
  python evaluation/run_evaluation.py
  
  # Run with specific evalset file
  python evaluation/run_evaluation.py --evalset evaluation/results/my_evalset.evalset.json
  
  # Run with detailed results
  python evaluation/run_evaluation.py --detailed
  
  # Run with custom agent directory
  python evaluation/run_evaluation.py --agent ./my-agent
        """,
    )

    parser.add_argument(
        "--agent", default="agent", help="Path to ADK agent directory (default: agent)"
    )
    parser.add_argument(
        "--evalset", help="Specific evalset file to use (default: auto-detect latest)"
    )
    parser.add_argument(
        "--evalset-dir",
        default="evaluation/results",
        help="Directory to search for evalset files (default: evaluation/results)",
    )
    parser.add_argument(
        "--config",
        default="evaluation/configs/config.json",
        help="Path to config file (default: evaluation/configs/config.json)",
    )
    parser.add_argument(
        "--working-dir",
        default=".",
        help="Working directory (default: current directory)",
    )
    parser.add_argument(
        "--detailed", action="store_true", help="Print detailed results"
    )

    args: argparse.Namespace = parser.parse_args()

    print("ADK Evaluation Runner")
    print("========================")

    # Check ADK installation
    if not check_adk_installation():
        return 1

    if args.evalset:
        evalset_file = args.evalset
        if not Path(evalset_file).exists():
            logger.error(f"Evalset file not found: {evalset_file}")
            return 1
        logger.info(f"Using specified evalset: {evalset_file}")
    else:
        # Find latest evalset file
        evalset_file = find_latest_evalset(args.evalset_dir)
        if not evalset_file:
            return 1
        logger.info(f"Using latest evalset: {evalset_file}")

    # Check if paths exist
    working_dir_path: Path = Path(args.working_dir)
    if not working_dir_path.exists():
        logger.error(f"Working directory not found: {args.working_dir}")
        return 1

    agent_path: Path = working_dir_path / args.agent
    if not agent_path.exists():
        logger.error(f"Agent directory not found: {agent_path}")
        logger.error("   Make sure you're running from the demo root directory")
        return 1

    config_path: Path = working_dir_path / args.config
    if not config_path.exists():
        logger.error(f"Config file not found: {config_path}")
        return 1

    # Check for required environment variables for the agent
    required_env_vars: list[str] = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_DEPLOYMENT_NAME",
    ]
    missing_vars: list[str] = [var for var in required_env_vars if not os.getenv(var)]

    if missing_vars:
        logger.error(
            f"Missing required environment variables: {', '.join(missing_vars)}"
        )
        logger.error(
            "   Copy .env.example to .env and configure Azure OpenAI settings for the agent"
        )
        return 1

    logger.info("All prerequisites met")

    # Run the evaluation
    return run_adk_evaluation(
        args.agent, evalset_file, args.config, args.working_dir, args.detailed
    )


if __name__ == "__main__":
    sys.exit(main())
