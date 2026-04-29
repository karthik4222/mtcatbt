from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from functools import lru_cache
import re

from app.core.config import get_settings

MOOD_LABELS = {"happy", "sad", "anxious", "angry", "stressed", "neutral"}

EMOTION_TO_MOOD = {
    "joy": "happy",
    "happiness": "happy",
    "sadness": "sad",
    "anger": "angry",
    "fear": "anxious",
    "surprise": "neutral",
    "love": "happy",
    "neutral": "neutral",
}

MOOD_KEYWORDS = {
    "anxious": (
        "worried",
        "worry",
        "panic",
        "anxious",
        "anxiety",
        "nervous",
        "uneasy",
        "restless",
        "scared",
        "afraid",
        "overthinking",
    ),
    "stressed": (
        "stressed",
        "stress",
        "burned out",
        "burnt out",
        "overwhelmed",
        "pressure",
        "exhausted",
        "drained",
        "tired",
        "fatigue",
    ),
    "angry": (
        "angry",
        "furious",
        "mad",
        "irritated",
        "annoyed",
        "frustrated",
        "upset",
    ),
    "sad": (
        "sad",
        "down",
        "hopeless",
        "empty",
        "lonely",
        "depressed",
        "cry",
        "crying",
        "low",
        "miserable",
    ),
    "happy": (
        "happy",
        "grateful",
        "calm",
        "good",
        "relieved",
        "great",
        "excited",
        "better",
        "hopeful",
        "content",
    ),
}

NEGATED_POSITIVE_PHRASES = (
    "not good",
    "not okay",
    "not ok",
    "not happy",
    "dont feel good",
    "don't feel good",
    "not feeling good",
)


@dataclass
class MoodPrediction:
    label: str
    score: float


class MoodClassifier:
    def __init__(self):
        self.settings = get_settings()
        self._pipeline = None
        self._load_failed = False
        self._executor = ThreadPoolExecutor(max_workers=1)

    def _load_pipeline(self):
        if self._pipeline is not None or self._load_failed:
            return
        try:
            from transformers import pipeline

            self._pipeline = pipeline(
                task="text-classification",
                model=self.settings.sentiment_model_name,
            )
        except Exception:
            self._load_failed = True

    def classify(self, text: str) -> MoodPrediction:
        mood, score = self._classify_with_rules(text)
        if not self.settings.enable_transformer_sentiment:
            return MoodPrediction(label=self._override_from_keywords(text, mood), score=score)

        self._load_pipeline()
        if self._pipeline is None:
            return MoodPrediction(label=self._override_from_keywords(text, mood), score=score)

        try:
            future = self._executor.submit(
                self._pipeline, text, truncation=True, top_k=self.settings.sentiment_top_k
            )
            raw = future.result(timeout=self.settings.sentiment_inference_timeout_seconds)
            candidates = raw[0] if raw and isinstance(raw[0], list) else raw
            if not candidates:
                return MoodPrediction(label=self._override_from_keywords(text, mood), score=score)

            best = sorted(candidates, key=lambda x: x.get("score", 0.0), reverse=True)[0]
            label = str(best.get("label", "")).lower()
            mapped = EMOTION_TO_MOOD.get(label, mood)
            mapped = mapped if mapped in MOOD_LABELS else "neutral"
            adjusted = self._override_from_keywords(text, mapped)
            return MoodPrediction(label=adjusted, score=float(best.get("score", score)))
        except FutureTimeoutError:
            return MoodPrediction(label=self._override_from_keywords(text, mood), score=score)
        except Exception:
            return MoodPrediction(label=self._override_from_keywords(text, mood), score=score)

    def _override_from_keywords(self, text: str, mood: str) -> str:
        scores = self._mood_keyword_scores(text)
        keyword_mood = self._select_mood(scores)
        if keyword_mood is not None:
            return keyword_mood
        return mood

    def _classify_with_rules(self, text: str) -> tuple[str, float]:
        scores = self._mood_keyword_scores(text)
        selected_mood = self._select_mood(scores)
        if selected_mood is not None:
            hit_count = scores[selected_mood]
            score = min(0.62 + (hit_count * 0.08), 0.92)
            return selected_mood, score
        return "neutral", 0.65

    def _mood_keyword_scores(self, text: str) -> dict[str, int]:
        normalized = self._normalize_text(text)
        tokens = set(normalized.split())
        scores = {label: 0 for label in MOOD_KEYWORDS}

        for mood, keywords in MOOD_KEYWORDS.items():
            for keyword in keywords:
                if " " in keyword:
                    if keyword in normalized:
                        scores[mood] += 1
                elif keyword in tokens:
                    scores[mood] += 1

        if any(phrase in normalized for phrase in NEGATED_POSITIVE_PHRASES):
            scores["sad"] += 2
            scores["happy"] = max(0, scores["happy"] - 1)

        return scores

    def _select_mood(self, scores: dict[str, int]) -> str | None:
        priority = {"anxious": 0, "stressed": 1, "angry": 2, "sad": 3, "happy": 4}
        ranked = sorted(scores.items(), key=lambda item: (-item[1], priority[item[0]]))
        top_mood, top_score = ranked[0]
        if top_score <= 0:
            return None
        return top_mood

    def _normalize_text(self, text: str) -> str:
        lowered = text.lower()
        lowered = re.sub(r"[^a-z0-9\s']", " ", lowered)
        lowered = re.sub(r"\s+", " ", lowered).strip()
        return lowered


@lru_cache
def get_mood_classifier() -> MoodClassifier:
    return MoodClassifier()
