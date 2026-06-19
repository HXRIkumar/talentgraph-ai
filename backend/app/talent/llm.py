"""talent/llm.py — provider-agnostic LLM factory + grounded rationale.

The runtime LLM is a CONFIG SWITCH (`LLM_PROVIDER`), never hardcoded:
  - "gemini"     -> google-generativeai (free; already wired)   [default]
  - "anthropic"  -> anthropic SDK (optional; only if a key is added later)
  - "openai"     -> openai SDK (chat.completions; OPENAI_API_KEY / OPENAI_MODEL)
  - TESTING / missing key -> deterministic mock (no network, no secret)

`rationale_llm(...)` asks the model for ONE sentence explaining a score using
ONLY the given contributors, then GUARDS the output: if the sentence names a
known ontology skill that isn't among the contributors, it regenerates once and
otherwise falls back to the deterministic grounded rationale. The LLM phrases;
it never introduces factors. This is the honesty contract made operational.
"""

from __future__ import annotations

import re
from functools import lru_cache

from app.config import settings
from app.talent.explain import Contributor, deterministic_rationale


# ─── Provider clients ─────────────────────────────────────────────────────────

class _MockLLM:
    """Deterministic, offline. Used under TESTING or when no key is configured.
    It does not invent anything — it just reflects the contributors back."""

    provider = "mock"

    def generate(self, prompt: str, system: str | None = None) -> str:
        # Pull the score label + factors the prompt embedded and echo a grounded line.
        return prompt.split("RATIONALE_SEED:", 1)[-1].strip() or "Score explained by the listed factors."


class _GeminiLLM:
    provider = "gemini"

    def __init__(self) -> None:
        import google.generativeai as genai
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._model = genai.GenerativeModel(getattr(settings, "GEMINI_MODEL", "gemini-1.5-flash-8b"))

    def generate(self, prompt: str, system: str | None = None) -> str:
        text = f"{system}\n\n{prompt}" if system else prompt
        resp = self._model.generate_content(text)
        return (resp.text or "").strip()


class _AnthropicLLM:  # pragma: no cover - optional, only if human adds a key
    provider = "anthropic"

    def __init__(self) -> None:
        import anthropic
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not set")
        self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._model = getattr(settings, "ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")

    def generate(self, prompt: str, system: str | None = None) -> str:
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=200,
            system=system or "",
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(getattr(b, "text", "") for b in msg.content).strip()


class _OpenAILLM:
    provider = "openai"

    def __init__(self) -> None:
        from openai import OpenAI
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set")
        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = getattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, prompt: str, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=0.2,   # low — we want grounded, deterministic phrasing
            max_tokens=300,
        )
        return (resp.choices[0].message.content or "").strip()


@lru_cache(maxsize=1)
def get_llm():
    """Return the configured LLM client, falling back to the offline mock when
    TESTING is set or the provider/key is unavailable. Never raises to callers."""
    if getattr(settings, "TESTING", False):
        return _MockLLM()
    provider = (getattr(settings, "LLM_PROVIDER", "gemini") or "gemini").lower()
    try:
        if provider == "anthropic":
            return _AnthropicLLM()
        if provider == "openai":
            return _OpenAILLM()
        return _GeminiLLM()
    except Exception:
        return _MockLLM()


# ─── Grounded rationale with hallucination guard ──────────────────────────────

_SYSTEM = (
    "You explain machine-produced scores to a candidate. Write exactly ONE short, "
    "plain sentence. Use ONLY the factors provided. Never introduce any skill, "
    "company, school, or attribute that is not in the factor list. No preamble."
)


def _known_skill_vocab() -> set[str]:
    try:
        from app.talent import store
        return {s["name"].lower() for s in store.get_skills()}
    except Exception:
        return set()


def rationale_is_grounded(text: str, allowed: set[str]) -> bool:
    """Reject a rationale that names a known ontology skill not in `allowed`."""
    vocab = _known_skill_vocab()
    allowed_l = {a.lower() for a in allowed}
    low = text.lower()
    for skill in vocab:
        if skill in allowed_l:
            continue
        # word-boundary match so 'r' / 'go' don't false-positive inside words
        if re.search(rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])", low):
            return False
    return True


def rationale_llm(label: str, value: float, contributors: list[Contributor]) -> str:
    """One grounded sentence explaining the score. LLM phrases; guard enforces
    that it introduces no factor outside `contributors`. Falls back to the
    deterministic grounded rationale on any failure or guard rejection."""
    allowed = {c.factor for c in contributors}
    seed = deterministic_rationale(label, value, contributors)
    pos = [c.factor for c in contributors if c.direction == "positive"]
    neg = [c.factor for c in contributors if c.direction == "negative"]
    prompt = (
        f"Score: {label} = {round(value * 100)}%.\n"
        f"Positive factors (present/learnable): {', '.join(pos) or 'none'}.\n"
        f"Negative factors (missing): {', '.join(neg) or 'none'}.\n"
        "Write ONE sentence explaining the score using ONLY these factors.\n"
        f"RATIONALE_SEED: {seed}"
    )
    llm = get_llm()
    for _ in range(2):
        try:
            out = llm.generate(prompt, system=_SYSTEM)
        except Exception:
            break
        out = out.strip().strip('"')
        if out and rationale_is_grounded(out, allowed):
            return out
    return seed
