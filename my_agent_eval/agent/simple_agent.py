"""Simple ADK agent implementation using Azure OpenAI."""

import os
from typing import Optional

from google.adk.agents.llm_agent import LlmAgent
from google.adk.models.lite_llm import LiteLlm


class SimpleAgent(LlmAgent):
    """A simple ADK agent using Azure OpenAI for demonstration purposes."""

    def __init__(self) -> None:
        """Initialize the agent with Azure OpenAI configuration from environment variables."""
        # Get required Azure OpenAI configuration from environment variables
        api_key: Optional[str] = os.getenv("AZURE_OPENAI_API_KEY")
        endpoint: Optional[str] = os.getenv("AZURE_OPENAI_ENDPOINT")
        deployment: str = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4")
        api_version: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-01-preview")

        # Validate required configuration
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY environment variable is required")
        if not endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT environment variable is required")

        # Create LiteLlm model with Azure OpenAI configuration
        model = LiteLlm(
            model=f"azure/{deployment}",
            api_key=api_key,
            api_base=endpoint,
            api_version=api_version,
        )

        super().__init__(
            name="simple_agent",
            model=model,
            instruction="You are a friendly assistant. Keep responses short and helpful.",
        )
