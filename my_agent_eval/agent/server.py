"""FastAPI server for the Simple ADK Agent."""

import uvicorn
from fastapi import FastAPI, HTTPException
from google.adk.runners import Runner
from google.adk.sessions.base_session_service import BaseSessionService
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types as genai_types
from pydantic import BaseModel

from .simple_agent import SimpleAgent

app = FastAPI(title="Simple ADK Agent API")

# Create agent and session service like in working backend
agent = SimpleAgent()
session_service: BaseSessionService = InMemorySessionService()  # type: ignore[assignment]
runner = Runner(
    app_name="simple_agent",
    agent=agent,
    session_service=session_service,
)


class AgentRequest(BaseModel):
    app_name: str
    message: str
    session_id: str
    streaming: bool = False


class AgentResponse(BaseModel):
    response: str
    session_id: str


@app.post("/api/agents/run")
async def run_agent(request: AgentRequest) -> AgentResponse:
    try:
        user_id: str = "demo_user"

        session = await session_service.get_session(
            app_name=request.app_name,
            user_id=user_id,
            session_id=request.session_id,
        )

        if not session:
            session = await session_service.create_session(
                app_name=request.app_name,
                user_id=user_id,
                session_id=request.session_id,
            )

        content: genai_types.Content = genai_types.Content(
            role="user",
            parts=[genai_types.Part.from_text(text=request.message)],
        )

        messages: list[str] = []
        async for event in runner.run_async(
            session_id=session.id,
            user_id=user_id,
            new_message=content,
        ):
            if event.content and event.content.parts and event.content.parts[0].text:
                text: str = event.content.parts[0].text
                messages.append(text)

        response_text: str = (
            "".join(messages) if messages else "Hello! How can I help you?"
        )

        return AgentResponse(
            response=response_text.strip(),
            session_id=request.session_id,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "agent": "simple_agent"}


def main() -> None:
    """Start the FastAPI server."""
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
