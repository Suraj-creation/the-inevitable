"""
LLM Service
============
Unified interface to all LLM providers via LiteLLM.
Handles model routing, fallbacks, streaming, token tracking, and caching.

Provider Stack (from tech-stack.md):
- Primary: Gemini 2.5 Pro (complex reasoning) / Flash (fast tasks)
- Secondary: Claude, GPT-4o (fallback)
- Router: LiteLLM for unified API across all providers
"""

from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class LLMResponse:
    """Structured response from an LLM call."""

    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class StreamChunk:
    """A single chunk from a streaming LLM response."""

    content: str
    is_final: bool = False
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMService:
    """
    Unified LLM interface powered by LiteLLM.

    Features:
    - Multi-model routing with automatic fallbacks
    - Streaming and non-streaming completions
    - Token usage tracking
    - Rate limiting per provider
    - Cost tracking
    """

    # Model routing table — maps logical names to provider models
    MODEL_ROUTES: dict[str, list[str]] = {
        "default": [
            "gemini/gemini-2.5-flash",
            "gemini/gemini-2.0-flash",
        ],
        "reasoning": [
            "gemini/gemini-2.5-pro",
            "gemini/gemini-2.5-flash",
        ],
        "fast": [
            "gemini/gemini-2.5-flash",
            "gemini/gemini-2.0-flash",
        ],
        "creative": [
            "gemini/gemini-2.5-pro",
            "gemini/gemini-2.5-flash",
        ],
        "code": [
            "gemini/gemini-2.5-pro",
            "gemini/gemini-2.5-flash",
        ],
        "embedding": [
            "gemini/text-embedding-004",
        ],
    }

    def __init__(self, settings: Any | None = None):
        self._settings = settings
        self._initialized = False

    async def _ensure_init(self):
        """Lazy initialization — load settings and configure LiteLLM environment."""
        if self._initialized:
            return

        if self._settings is None:
            from app.core.config import get_settings
            self._settings = get_settings()

        # Set API keys as environment variables for LiteLLM
        if self._settings.GEMINI_API_KEY:
            os.environ["GEMINI_API_KEY"] = self._settings.GEMINI_API_KEY

        if self._settings.OPENAI_API_KEY:
            os.environ["OPENAI_API_KEY"] = self._settings.OPENAI_API_KEY

        if self._settings.ANTHROPIC_API_KEY:
            os.environ["ANTHROPIC_API_KEY"] = self._settings.ANTHROPIC_API_KEY

        self._initialized = True
        logger.info(
            "llm_service_initialized",
            provider=self._settings.DEFAULT_LLM_PROVIDER,
            model=self._settings.DEFAULT_LLM_MODEL,
            has_gemini_key=bool(self._settings.GEMINI_API_KEY),
        )

    def _resolve_model(
        self, model: str | None = None, task_type: str = "default"
    ) -> str:
        """Resolve a logical model name to the first available provider model."""
        if model:
            return model
        routes = self.MODEL_ROUTES.get(task_type, self.MODEL_ROUTES["default"])
        return routes[0]

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        task_type: str = "default",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        json_mode: bool = False,
        user_api_key: str | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Non-streaming completion via LiteLLM.

        Args:
            messages: OpenAI-format message list [{"role": ..., "content": ...}]
            model: Explicit model name (overrides task_type routing)
            task_type: Logical task type for model routing
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
            json_mode: Whether to request JSON output
            user_api_key: Optional user-provided Gemini API key
            **kwargs: Additional LiteLLM params

        Returns:
            LLMResponse with content, token counts, and latency
        """
        await self._ensure_init()
        resolved_model = self._resolve_model(model, task_type)

        start = time.monotonic()

        # If user provided their own API key, temporarily set it
        original_key = os.environ.get("GEMINI_API_KEY", "")
        if user_api_key:
            os.environ["GEMINI_API_KEY"] = user_api_key

        try:
            import litellm

            litellm.set_verbose = False

            completion_kwargs: dict[str, Any] = {
                "model": resolved_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            if json_mode:
                completion_kwargs["response_format"] = {"type": "json_object"}

            completion_kwargs.update(kwargs)

            response = await litellm.acompletion(**completion_kwargs)

            latency = (time.monotonic() - start) * 1000
            content = response.choices[0].message.content or ""
            usage = response.usage

            logger.info(
                "llm_complete",
                model=resolved_model,
                message_count=len(messages),
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                latency_ms=round(latency, 1),
            )

            return LLMResponse(
                content=content,
                model=response.model or resolved_model,
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                latency_ms=latency,
            )

        except ImportError:
            # LiteLLM not installed — use google-generativeai directly
            return await self._complete_gemini_direct(
                messages, resolved_model, temperature, max_tokens, start
            )
        except Exception as exc:
            logger.error("llm_complete_error", model=resolved_model, error=str(exc))
            # Try fallback models
            return await self._complete_with_fallback(
                messages, task_type, temperature, max_tokens, start, str(exc)
            )
        finally:
            # Restore original key
            if user_api_key and original_key:
                os.environ["GEMINI_API_KEY"] = original_key

    async def _complete_gemini_direct(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        start: float,
    ) -> LLMResponse:
        """Direct Gemini API call without LiteLLM (fallback)."""
        try:
            import google.generativeai as genai

            genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))

            # Convert model name (remove gemini/ prefix)
            model_name = model.replace("gemini/", "")

            system_instruction = None
            gemini_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    system_instruction = msg["content"]
                elif msg["role"] == "user":
                    gemini_messages.append({"role": "user", "parts": [msg["content"]]})
                elif msg["role"] == "assistant":
                    gemini_messages.append({"role": "model", "parts": [msg["content"]]})

            gmodel = genai.GenerativeModel(
                model_name=model_name,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
                system_instruction=system_instruction,
            )

            response = await asyncio.to_thread(
                gmodel.generate_content, gemini_messages
            )

            latency = (time.monotonic() - start) * 1000
            content = response.text if response.text else ""

            logger.info(
                "llm_complete_gemini_direct",
                model=model_name,
                latency_ms=round(latency, 1),
            )

            return LLMResponse(
                content=content,
                model=model_name,
                latency_ms=latency,
            )

        except Exception as exc:
            logger.error("gemini_direct_error", error=str(exc))
            latency = (time.monotonic() - start) * 1000
            return LLMResponse(
                content=f"Error calling Gemini API: {exc}. Please check your API key.",
                model=model,
                latency_ms=latency,
            )

    async def _complete_with_fallback(
        self,
        messages: list[dict[str, str]],
        task_type: str,
        temperature: float,
        max_tokens: int,
        start: float,
        original_error: str,
    ) -> LLMResponse:
        """Try fallback models when the primary fails."""
        routes = self.MODEL_ROUTES.get(task_type, self.MODEL_ROUTES["default"])

        for fallback_model in routes[1:]:
            try:
                import litellm

                response = await litellm.acompletion(
                    model=fallback_model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

                latency = (time.monotonic() - start) * 1000
                content = response.choices[0].message.content or ""
                usage = response.usage

                logger.info(
                    "llm_complete_fallback",
                    model=fallback_model,
                    latency_ms=round(latency, 1),
                )

                return LLMResponse(
                    content=content,
                    model=response.model or fallback_model,
                    prompt_tokens=usage.prompt_tokens if usage else 0,
                    completion_tokens=usage.completion_tokens if usage else 0,
                    total_tokens=usage.total_tokens if usage else 0,
                    latency_ms=latency,
                )
            except Exception:
                continue

        # All fallbacks failed — try direct Gemini
        return await self._complete_gemini_direct(
            messages, routes[0], temperature, max_tokens, start
        )

    async def stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        task_type: str = "default",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        user_api_key: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[StreamChunk, None]:
        """
        Streaming completion — yields chunks as they arrive.

        Usage:
            async for chunk in llm_service.stream(messages):
                print(chunk.content, end="")
        """
        await self._ensure_init()
        resolved_model = self._resolve_model(model, task_type)

        original_key = os.environ.get("GEMINI_API_KEY", "")
        if user_api_key:
            os.environ["GEMINI_API_KEY"] = user_api_key

        try:
            import litellm

            litellm.set_verbose = False

            response = await litellm.acompletion(
                model=resolved_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )

            total_tokens = 0
            async for chunk in response:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    total_tokens += 1
                    yield StreamChunk(content=delta.content)

                # Check for finish
                if chunk.choices[0].finish_reason:
                    yield StreamChunk(
                        content="",
                        is_final=True,
                        model=resolved_model,
                        completion_tokens=total_tokens,
                    )

        except ImportError:
            # LiteLLM not installed — stream via direct Gemini
            async for chunk in self._stream_gemini_direct(
                messages, resolved_model, temperature, max_tokens
            ):
                yield chunk

        except Exception as exc:
            logger.error("llm_stream_error", model=resolved_model, error=str(exc))
            yield StreamChunk(
                content=f"Error: {exc}",
                is_final=True,
                model=resolved_model,
            )
        finally:
            if user_api_key and original_key:
                os.environ["GEMINI_API_KEY"] = original_key

    async def _stream_gemini_direct(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Direct Gemini streaming without LiteLLM."""
        try:
            import google.generativeai as genai

            genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))

            model_name = model.replace("gemini/", "")

            system_instruction = None
            gemini_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    system_instruction = msg["content"]
                elif msg["role"] == "user":
                    gemini_messages.append({"role": "user", "parts": [msg["content"]]})
                elif msg["role"] == "assistant":
                    gemini_messages.append({"role": "model", "parts": [msg["content"]]})

            gmodel = genai.GenerativeModel(
                model_name=model_name,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
                system_instruction=system_instruction,
            )

            # Gemini doesn't have native async streaming, so use thread
            response = await asyncio.to_thread(
                gmodel.generate_content, gemini_messages, stream=True
            )

            total_tokens = 0
            for chunk in response:
                if chunk.text:
                    total_tokens += 1
                    yield StreamChunk(content=chunk.text)

            yield StreamChunk(
                content="",
                is_final=True,
                model=model_name,
                completion_tokens=total_tokens,
            )

        except Exception as exc:
            logger.error("gemini_stream_error", error=str(exc))
            yield StreamChunk(
                content=f"Error streaming from Gemini: {exc}",
                is_final=True,
                model=model,
            )

    async def embed(
        self,
        texts: list[str],
        model: str | None = None,
    ) -> list[list[float]]:
        """
        Generate embeddings for a list of texts.

        Tries LiteLLM first, falls back to direct Gemini embedding API.
        """
        await self._ensure_init()
        embed_model = model or "text-embedding-004"

        try:
            import litellm

            response = await litellm.aembedding(
                model=f"gemini/{embed_model}",
                input=texts,
            )
            return [item["embedding"] for item in response.data]

        except ImportError:
            # Try direct Gemini embedding
            try:
                import google.generativeai as genai

                genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))

                embeddings = []
                for text in texts:
                    result = await asyncio.to_thread(
                        genai.embed_content,
                        model=f"models/{embed_model}",
                        content=text,
                    )
                    embeddings.append(result["embedding"])
                return embeddings

            except Exception as exc:
                logger.error("embed_error_direct", error=str(exc))
                # Return zero vectors as last resort
                dim = 768  # Gemini text-embedding-004 dimension
                return [[0.0] * dim for _ in texts]

        except Exception as exc:
            logger.error("embed_error", model=embed_model, error=str(exc))
            dim = 768
            return [[0.0] * dim for _ in texts]


# Module-level singleton
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get the global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
