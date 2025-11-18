"""FastAPI server for the Simple ADK Agent."""

import logging
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from google.adk.runners import Runner
from google.adk.sessions.base_session_service import BaseSessionService
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types as genai_types
from pydantic import BaseModel

from .simple_agent import SimpleAgent

# Configure logging to see our enhanced event capture
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
_LOGGER = logging.getLogger(__name__)

app = FastAPI(title="Simple ADK Agent API")

# Create agent and session service like in working backend
agent = SimpleAgent()
session_service: BaseSessionService = InMemorySessionService()  # type: ignore[assignment]
runner = Runner(
    app_name="simple_agent",
    agent=agent,
    session_service=session_service,
)


class MessageResponse(BaseModel):
    text: str
    session_id: str


class AgentRunRequest(BaseModel):
    app_name: str
    message: str
    session_id: str
    streaming: bool = False
    include_events: bool = False  # Flag to include full events for evalset generation


class AgentRunResponse(BaseModel):
    messages: list[MessageResponse]
    # Add full event details for debugging/evalset generation
    full_events: Optional[list] = None


@app.post("/api/agents/run")
async def chat_completion(request: AgentRunRequest) -> AgentRunResponse:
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

        messages: list[MessageResponse] = []
        full_events: list = []

        async for event in runner.run_async(
            session_id=session.id,
            user_id=user_id,
            new_message=content,
        ):
            # Capture event data for evalset generation
            event_dict = {
                "author": event.author,
                "invocation_id": event.invocation_id,
                "content": None
            }
            
            if event.content:
                # Capture all content including function calls
                parts = []
                for part in event.content.parts:
                    part_dict = {"role": event.content.role}
                    if part.text:
                        part_dict["text"] = part.text
                    elif hasattr(part, 'function_call') and part.function_call:
                        part_dict["function_call"] = {
                            "id": part.function_call.id,
                            "name": part.function_call.name,
                            "args": dict(part.function_call.args) if part.function_call.args else {}
                        }
                    elif hasattr(part, 'function_response') and part.function_response:
                        part_dict["function_response"] = {
                            "id": part.function_response.id,
                            "name": part.function_response.name,
                            "response": part.function_response.response
                        }
                    parts.append(part_dict)
                
                event_dict["content"] = {
                    "role": event.content.role,
                    "parts": parts
                }
            
            full_events.append(event_dict)
            
            # Enhanced logging for better visibility
            if event.content and event.content.parts:
                if event.content.parts[0].text:
                    _LOGGER.info("💬 Text response: %s...", event.content.parts[0].text[:50])
                elif hasattr(event.content.parts[0], "function_call") and event.content.parts[0].function_call:
                    _LOGGER.info("🔧 Tool call: %s", event.content.parts[0].function_call.name)
                elif hasattr(event.content.parts[0], "function_response") and event.content.parts[0].function_response:
                    _LOGGER.info("🔨 Tool response: %s", event.content.parts[0].function_response.name)
            
            # Log all events when capturing for evalset generation
            if request.include_events:
                _LOGGER.info("📊 Event captured: author=%s, content_type=%s", 
                           event.author, 
                           "text" if event.content and event.content.parts and event.content.parts[0].text else "other")
            
            # Existing message processing code
            if event.content and event.content.parts and event.content.parts[0].text:
                text: str = event.content.parts[0].text
                messages.append(MessageResponse(
                    text=text,
                    session_id=request.session_id
                ))

        # Ensure we have at least one message
        if not messages:
            messages.append(MessageResponse(
                text="Hello! How can I help you?",
                session_id=request.session_id
            ))

        # Return enhanced response with events if requested, otherwise clean response
        if request.include_events:
            _LOGGER.info("📋 Returning %d events for evalset generation (session %s)",
                        len(full_events), request.session_id)
            return AgentRunResponse(messages=messages, full_events=full_events)
        else:
            return AgentRunResponse(messages=messages)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "agent": "simple_agent"}


def main() -> None:
    """Start the FastAPI server."""
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
