"""Async OpenAI-compatible client with a configured provider fallback."""

import logging
from collections.abc import Sequence
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import LLMError

logger = logging.getLogger(__name__)

_UNAVAILABLE_MESSAGE = "Le service de chatbot est momentanément indisponible."
_TIMEOUT = 25.0


class _EmptyCompletionError(Exception):
    """Raised when a provider returns no usable assistant content."""


class ChatbotClient:
    """Call the primary LLM provider and conditionally retry on the fallback."""

    async def complete(self, messages: Sequence[dict[str, str]]) -> str:
        """Return a completion, retrying eligible primary failures once."""
        try:
            return await self._request(
                "primary",
                settings.LLM_BASE_URL,
                settings.LLM_API_KEY,
                settings.LLM_MODEL,
                messages,
            )
        except (httpx.TimeoutException, _EmptyCompletionError) as exc:
            logger.warning("Chatbot primary provider failed; trying fallback (%s)", type(exc).__name__)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 429 and exc.response.status_code < 500:
                logger.error(
                    "Chatbot primary provider returned non-retryable HTTP %s",
                    exc.response.status_code,
                )
                raise LLMError(_UNAVAILABLE_MESSAGE) from exc
            logger.warning(
                "Chatbot primary provider returned HTTP %s; trying fallback",
                exc.response.status_code,
            )
        except httpx.HTTPError as exc:
            logger.error("Chatbot primary provider request failed (%s)", type(exc).__name__)
            raise LLMError(_UNAVAILABLE_MESSAGE) from exc
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            logger.error("Chatbot primary provider returned an invalid response")
            raise LLMError(_UNAVAILABLE_MESSAGE) from exc

        try:
            return await self._request(
                "fallback",
                settings.LLM_FALLBACK_BASE_URL,
                settings.LLM_FALLBACK_API_KEY,
                settings.LLM_FALLBACK_MODEL,
                messages,
            )
        except (httpx.HTTPError, _EmptyCompletionError, ValueError, TypeError, KeyError, IndexError) as exc:
            logger.error("Chatbot fallback provider failed (%s)", type(exc).__name__)
            raise LLMError(_UNAVAILABLE_MESSAGE) from exc

    async def _request(
        self,
        provider: str,
        base_url: str,
        api_key: str,
        model: str,
        messages: Sequence[dict[str, str]],
    ) -> str:
        """Send one completion request without logging credentials."""
        url = f"{base_url.rstrip('/')}/chat/completions"
        logger.info("Chatbot provider request started provider=%s", provider)
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": list(messages)},
            )
        response.raise_for_status()
        payload: Any = response.json()
        choices = payload.get("choices") if isinstance(payload, dict) else None
        if not isinstance(choices, list) or not choices:
            raise _EmptyCompletionError
        first_choice = choices[0]
        message = first_choice.get("message") if isinstance(first_choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise _EmptyCompletionError
        logger.info("Chatbot provider request completed provider=%s", provider)
        return content.strip()
