"""SmartLogi chatbot prompt construction and orchestration."""

from app.modules.chatbot.client import ChatbotClient
from app.modules.chatbot.mapper import to_response
from app.modules.chatbot.schemas import ChatRequest, ChatResponse

SYSTEM_PROMPT = (
    "Vous êtes l'assistant virtuel de SmartLogi SDMS, un service de livraison de colis. "
    "Répondez en français, avec clarté et courtoisie. Aidez uniquement sur les services "
    "SmartLogi, le suivi des colis à partir d'un numéro de suivi, les étapes de livraison "
    "et les informations pratiques de réception. Expliquez comment retrouver un numéro "
    "de suivi ou contacter le service client si une information personnelle ou un accès "
    "au compte est nécessaire. Ne prétendez jamais consulter des données de colis ou de "
    "compte auxquelles vous n'avez pas accès. Pour toute autre demande, rappelez poliment "
    "que vous êtes spécialisé dans les livraisons SmartLogi."
)


class ChatbotService:
    """Build scoped conversation messages and request an LLM completion."""

    def __init__(self, client: ChatbotClient | None = None) -> None:
        self.client = client or ChatbotClient()

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Return an answer informed by prior conversation history."""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(message.model_dump() for message in request.history)
        messages.append({"role": "user", "content": request.message})
        return to_response(await self.client.complete(messages))
