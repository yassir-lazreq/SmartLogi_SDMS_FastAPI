"""Map chatbot content to the public API response."""

from app.modules.chatbot.schemas import ChatResponse


def to_response(reply: str) -> ChatResponse:
    """Build the chatbot API response."""
    return ChatResponse(reply=reply)
