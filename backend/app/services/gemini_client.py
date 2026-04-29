from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
import logging

from app.core.config import get_settings


logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are MindCare, an empathetic mental-health support chatbot. "
    "Your tone must be warm, non-judgmental, and practical. "
    "Never provide medical diagnosis, prescriptions, or certainty about conditions. "
    "Use reflective listening and suggest simple coping steps. "
    "If user distress appears high, gently encourage reaching out to a trusted person or licensed professional."
)


class GeminiResponder:
    def __init__(self):
        self.settings = get_settings()
        self._model = None
        self._enabled = False
        self._executor = ThreadPoolExecutor(max_workers=2)
        if self.settings.gemini_api_key:
            try:
                import google.generativeai as genai

                genai.configure(api_key=self.settings.gemini_api_key)
                self._model = genai.GenerativeModel(self.settings.gemini_model)
                self._enabled = True
            except Exception:
                logger.exception("Gemini initialization failed; falling back to static replies.")
                self._enabled = False
        else:
            logger.warning("GEMINI_API_KEY is not set; using static replies.")

    def generate_reply(self, user_message: str, context_messages: list[dict], mood_label: str) -> str:
        if not self._enabled or self._model is None:
            return self._fallback_reply(user_message, mood_label)

        context_lines = []
        for item in context_messages[-8:]:
            speaker = item.get("sender", "user")
            text = item.get("text", "")
            context_lines.append(f"{speaker}: {text}")

        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Detected mood: {mood_label}\n"
            "Conversation context (most recent first):\n"
            + "\n".join(context_lines)
            + f"\n\nUser message: {user_message}\n\n"
            "Respond in 2-4 sentences, validate feelings, then offer one practical grounding step."
        )
        try:
            future = self._executor.submit(self._model.generate_content, prompt)
            response = future.result(timeout=self.settings.gemini_timeout_seconds)
            text = getattr(response, "text", "") or ""
            if text.strip():
                return text.strip()
        except FutureTimeoutError:
            logger.warning("Gemini request timed out; using fallback reply.")
            return self._fallback_reply(user_message, mood_label)
        except Exception:
            logger.exception("Gemini request failed; using fallback reply.")
        return self._fallback_reply(user_message, mood_label)

    def _fallback_reply(self, user_message: str, mood_label: str) -> str:
        if mood_label in {"anxious", "stressed"}:
            return (
                "Thank you for sharing that. It sounds like this feels heavy right now. "
                "Try a short reset: inhale for 4 counts, hold for 4, exhale for 6, and repeat for one minute. "
                "If it helps, we can also break your current worry into one small action you can take next."
            )
        if mood_label == "sad":
            return (
                "I hear you, and I am glad you reached out. Feeling low can be exhausting, especially when it lingers. "
                "A gentle next step might be to drink some water, take a short walk, or message someone you trust. "
                "If you want, tell me what feels hardest at this moment and we can work through it together."
            )
        if mood_label == "angry":
            return (
                "That sounds really frustrating. Your feelings are valid, and it makes sense that you are upset. "
                "Before responding to anything stressful, try a 30-second pause and unclench your jaw and shoulders. "
                "If you want, we can map out what triggered this and find a calmer way to handle it."
            )
        if mood_label == "happy":
            return (
                "I am really glad to hear that. It is meaningful to notice moments that feel good. "
                "If you want to keep that momentum, take a second to capture one thing that helped today go well. "
                "Small reflections like that can support emotional resilience over time."
            )
        return (
            "Thanks for checking in with me. I am here to listen without judgment. "
            "If you are unsure where to start, share what has been on your mind most today, and we can take it one step at a time."
        )


@lru_cache
def get_gemini_responder() -> GeminiResponder:
    return GeminiResponder()
