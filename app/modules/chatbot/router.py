"""HTTP endpoints for the SmartLogi chatbot."""

from fastapi import APIRouter, Depends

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
) -> ChatResponse:
    """Answer a SmartLogi delivery-related question."""
    return await service.chat(request)
