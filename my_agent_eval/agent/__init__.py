"""Main entry point for the ADK demo agent."""

import asyncio
from typing import List

from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types as genai_types

from .simple_agent import SimpleAgent

# Create agent instance
agent: SimpleAgent = SimpleAgent()


def main() -> None:
    """Run the interactive chat demo."""
    print("Starting ADK Demo Agent...")
    print("Type 'quit' to exit\n")

    async def chat() -> None:
        """Handle async chat interaction."""
        runner: Runner = Runner(
            app_name="demo_agent",
            agent=agent,
            session_service=InMemorySessionService(),
        )

        session = await runner.session_service.create_session(
            app_name="demo_agent", user_id="demo_user"
        )

        while True:
            user_input: str = input("You: ").strip()

            if user_input.lower() in ["quit", "exit", "q"]:
                print("Goodbye!")
                break

            if not user_input:
                continue

            content: genai_types.Content = genai_types.Content(
                role="user", parts=[genai_types.Part.from_text(text=user_input)]
            )

            try:
                async for event in runner.run_async(
                    user_id=session.user_id, session_id=session.id, new_message=content
                ):
                    if hasattr(event, "content") and event.content:
                        for part in event.content.parts:
                            if hasattr(part, "text") and part.text:
                                print(f"\nAgent: {part.text}\n")
            except Exception as e:
                print(f"Error: {e}\n")

    asyncio.run(chat())


if __name__ == "__main__":
    main()
