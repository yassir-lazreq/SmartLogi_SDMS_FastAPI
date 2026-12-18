"""HTTP endpoints for the SmartLogi chatbot."""

from fastapi import APIRouter, Depends

from app.core.deps import require_role
from app.modules.chatbot.schemas import ChatRequest, ChatResponse
from app.modules.chatbot.service import ChatbotService

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


def get_chatbot_service() -> ChatbotService:
    """Build the chatbot service."""
    return ChatbotService()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    service: ChatbotService = Depends(get_chatbot_service),
    _: dict[str, str | int | None] = Depends(require_role("client", "recipient")),
) -> ChatResponse:
    """Answer a SmartLogi delivery-related question."""
    return await service.chat(request)
