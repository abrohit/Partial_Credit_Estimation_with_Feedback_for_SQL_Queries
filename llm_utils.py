import time, re, logging, tiktoken, threading
import json as _json
from collections import deque
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter

# OpenAI-specific exception for output truncation.
# Imported safely so the module still works with Anthropic/Google-only setups.
try:
    from openai import LengthFinishReasonError as _OAILengthError
except ImportError:
    _OAILengthError = None

# Anthropic-specific exceptions for rate limiting.
try:
    from anthropic import RateLimitError as _AnthropicRateLimitError
except ImportError:
    _AnthropicRateLimitError = None

# Instruction injected into the messages when the model's *output* is truncated.
_CONCISENESS_INSTRUCTION = (
    "IMPORTANT: Your previous response was too long and got cut off. "
    "You MUST be much more concise this time. "
    "For the 'explanation' field, use at most 2-3 short sentences. "
    "For the 'grade' field, return only the numeric score. "
    "Do NOT repeat the rubric, schema, or student query in your response."
)

logger = logging.getLogger("llm_utils")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _fh = logging.FileHandler("llm_utils.log", mode="w")
    _fh.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(_fh)
    logger.addHandler(logging.StreamHandler())  # also keep console output

# OUTPUT TOKEN RATE LIMITER
class OutputTokenRateLimiter:
    def __init__(self, tokens_per_minute: int):
        self.limit = tokens_per_minute
        self._window: deque[tuple[float, int]] = deque()  # (timestamp, token_count)
        self._lock = threading.Lock()
        self._total_used = 0  # running sum of tokens in the window

    def _evict_expired(self) -> None:
        """Remove entries older than 60 seconds."""
        cutoff = time.monotonic() - 60.0
        while self._window and self._window[0][0] < cutoff:
            _, tokens = self._window.popleft()
            self._total_used -= tokens

    @property
    def remaining(self) -> int:
        """Tokens remaining in the current 60-second window."""
        with self._lock:
            self._evict_expired()
            return max(0, self.limit - self._total_used)

    def acquire(self, estimated_tokens: int = 0) -> None:
        needed = max(estimated_tokens, 1)  # need at least some room
        while True:
            with self._lock:
                self._evict_expired()
                available = self.limit - self._total_used
                if available >= needed or available >= self.limit * 0.1:
                    # Either we have full budget or at least 10% headroom.
                    # The 10% rule prevents deadlocks when a single response
                    # might exceed the estimate.
                    return
                # Calculate how long until enough tokens age out.
                if self._window:
                    oldest_ts = self._window[0][0]
                    wait_time = (oldest_ts + 60.0) - time.monotonic() + 0.1
                else:
                    wait_time = 1.0

            logger.info(
                "OTPM budget low (%d/%d tokens used). Sleeping %.1fs for tokens to free up.",
                self._total_used, self.limit, wait_time,
            )
            time.sleep(max(wait_time, 0.1))

    def record(self, token_count: int) -> None:
        """Record that ``token_count`` output tokens were just consumed."""
        if token_count <= 0:
            return
        with self._lock:
            self._evict_expired()
            self._window.append((time.monotonic(), token_count))
            self._total_used += token_count
            logger.debug(
                "OTPM recorded %d tokens. Window total: %d/%d.",
                token_count, self._total_used, self.limit,
            )

def _estimate_output_tokens(result: Any, model_name: str = "gpt-4o-mini") -> int:
    try:
        if hasattr(result, "model_dump_json"):
            text = result.model_dump_json()
        elif hasattr(result, "json"):
            text = result.json()
        elif isinstance(result, str):
            text = result
        elif isinstance(result, dict):
            text = _json.dumps(result)
        else:
            text = str(result)
        return _estimate_tokens(text, model_name)
    except Exception:
        return 0

# CONTEXT-LENGTH HELPERS
MODEL_CONTEXT_LIMITS: dict[str, int] = {
    # OpenAI
    "gpt-4o-mini":          128_000,
    "gpt-4o":               128_000,
    "gpt-4-turbo":          128_000,
    "gpt-4":                  8_192,
    "gpt-3.5-turbo":        16_385,
    "gpt-5.2":              400_000,
    # Anthropic
    "claude-sonnet-4-20250514": 200_000,
    "claude-3-5-sonnet":    200_000,
    "claude-3-opus":        200_000,
    "claude-3-haiku":       200_000,
    # Google
    "gemini-2.0-flash":   1_048_576,
    "gemini-1.5-pro":     2_097_152,
}
# Keep a safety margin so the model still has room for its reply.
CONTEXT_SAFETY_MARGIN = 0.85

def _estimate_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    try:
        enc = tiktoken.encoding_for_model(model)
        return len(enc.encode(text))
    except Exception:
        # Rough heuristic: ~4 chars per token
        logger.debug(
            "tiktoken unavailable for model '%s'. Using char-based heuristic.", model
        )
        return len(text) // 4

def _get_context_limit(model_name: str) -> int:
    for key, limit in MODEL_CONTEXT_LIMITS.items():
        if key in model_name.lower():
            return int(limit * CONTEXT_SAFETY_MARGIN)
    logger.warning(
        "Model '%s' not found in MODEL_CONTEXT_LIMITS. Falling back to 8,192 tokens.",
        model_name,
    )
    return int(8_192 * CONTEXT_SAFETY_MARGIN)

def _flatten_messages(messages: list[dict]) -> str:
    return "\n".join(m.get("content", "") for m in messages)

def truncate_context(
    messages: list[dict],
    model_name: str = "gpt-4o-mini",
    strategy: str = "trim_middle_user",
) -> list[dict]:
    limit = _get_context_limit(model_name)
    total = _estimate_tokens(_flatten_messages(messages), model_name)

    if total <= limit:
        return messages

    overshoot = total - limit
    logger.warning(
        "Context exceeds limit by ~%d tokens. Truncating with strategy='%s'.",
        overshoot,
        strategy,
    )

    msgs = [dict(m) for m in messages]

    if strategy == "trim_middle_user":
        user_indices = [i for i, m in enumerate(msgs) if m["role"] == "user"]
        if not user_indices:
            logger.warning(
                "trim_middle_user: No user messages found to trim. Returning as-is."
            )
            return msgs

        longest_idx = max(user_indices, key=lambda i: len(msgs[i]["content"]))
        content = msgs[longest_idx]["content"]

        chars_to_remove = overshoot * 4 + 200  # small extra buffer
        mid = len(content) // 2
        half = chars_to_remove // 2
        start, end = max(0, mid - half), min(len(content), mid + half)

        trimmed = (
            content[:start]
            + "\n... [TRUNCATED FOR CONTEXT LENGTH] ...\n"
            + content[end:]
        )
        msgs[longest_idx]["content"] = trimmed
        logger.info(
            "Trimmed message[%d]: removed ~%d chars (from %d to %d chars).",
            longest_idx, end - start, len(content), len(trimmed),
        )
    elif strategy == "drop_oldest":
        dropped_count = 0
        while _estimate_tokens(_flatten_messages(msgs), model_name) > limit:
            for i, m in enumerate(msgs):
                if m["role"] != "system":
                    logger.debug("drop_oldest: Dropping message[%d] (role=%s).", i, m["role"])
                    msgs.pop(i)
                    dropped_count += 1
                    break
            else:
                logger.warning(
                    "drop_oldest: Only system messages remain. Cannot trim further."
                )
                break  # only system messages left
        if dropped_count:
            logger.info("drop_oldest: Dropped %d non-system messages.", dropped_count)

    return msgs

# ERROR CLASSIFICATION
_RATE_LIMIT_PATTERNS = re.compile(
    r"rate.?limit|429|too many requests|tokens?.per.minute|requests?.per.minute"
    r"|quota|throttl|capacity|overloaded",
    re.IGNORECASE,
)
_CONTEXT_LENGTH_PATTERNS = re.compile(
    r"context.length|max.tokens|maximum.context|too.long|token.limit"
    r"|reduce.the.length|input.too.large|content.too.large"
    r"|max_tokens|context_length_exceeded",
    re.IGNORECASE,
)

# Anthropic OTPM patterns – checked BEFORE generic rate-limit so we can
# distinguish "output tokens per minute" from "input tokens per minute" / RPM.
_OUTPUT_TPM_PATTERNS = re.compile(
    r"output.token|output_token",
    re.IGNORECASE,
)

def _is_output_tpm_error(exc: Exception) -> bool:
    msg = str(exc)

    if _AnthropicRateLimitError is not None and isinstance(exc, _AnthropicRateLimitError):
        if _OUTPUT_TPM_PATTERNS.search(msg):
            return True

    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status == 429 and _OUTPUT_TPM_PATTERNS.search(msg):
        return True
    
    if _OUTPUT_TPM_PATTERNS.search(msg) and _RATE_LIMIT_PATTERNS.search(msg):
        return True

    return False

def _is_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc)
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status == 429:
        return True
    return bool(_RATE_LIMIT_PATTERNS.search(msg))

def _is_context_length_error(exc: Exception) -> bool:
    msg = str(exc)
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status == 400 and _CONTEXT_LENGTH_PATTERNS.search(msg):
        return True
    return bool(_CONTEXT_LENGTH_PATTERNS.search(msg))

def _is_transient_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(status, int) and status >= 500:
        return True
    msg = str(exc).lower()
    return any(kw in msg for kw in ("timeout", "connection", "502", "503", "504"))

def _is_output_length_error(exc: Exception) -> bool:
    if _OAILengthError is not None and isinstance(exc, _OAILengthError):
        return True

    msg = str(exc).lower()
    return any(
        kw in msg
        for kw in (
            "length_limit",
            "lengthfinishreason",
            "length limit was reached",
            "finish_reason.*length",
            "output too long",
        )
    )

def _extract_retry_after(exc: Exception) -> Optional[float]:
    for attr in ("response", "headers"):
        obj = getattr(exc, attr, None)
        if obj is not None:
            headers = getattr(obj, "headers", obj)
            if hasattr(headers, "get"):
                val = headers.get("retry-after") or headers.get("Retry-After")
                if val:
                    try:
                        return float(val)
                    except ValueError:
                        pass
    match = re.search(r"try again in (\d+\.?\d*)\s*s", str(exc), re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None

# SAFE INVOKE WITH RETRIES
def safe_invoke(
    llm,
    messages: list[dict],
    *,
    model_name: str = "gpt-4o-mini",
    max_retries: int = 5,
    initial_wait: float = 2.0,
    max_wait: float = 120.0,
    backoff_factor: float = 2.0,
    truncation_strategy: str = "trim_middle_user",
    context_retry_limit: int = 2,
    output_tpm_limiter: Optional[OutputTokenRateLimiter] = None,
) -> Any:
    wait = initial_wait
    context_retries = 0
    output_length_retries = 0
    output_length_retry_limit = 2
    current_messages = list(messages)

    for attempt in range(1, max_retries + 1):
        try:
            if output_tpm_limiter is not None:
                output_tpm_limiter.acquire()

            result = llm.invoke(current_messages)

            if output_tpm_limiter is not None:
                est_tokens = _estimate_output_tokens(result, model_name)
                output_tpm_limiter.record(est_tokens)

            if attempt > 1:
                logger.info(
                    "LLM call succeeded on attempt %d/%d.", attempt, max_retries
                )
            return result

        except Exception as exc:
            print(exc)
            if _is_output_length_error(exc):
                output_length_retries += 1
                if output_length_retries > output_length_retry_limit:
                    logger.error(
                        "Output still too long after %d conciseness retries. Giving up.",
                        output_length_retries - 1,
                    )
                    raise
                logger.warning(
                    "Output truncated (LengthFinishReasonError, attempt %d/%d). "
                    "Injecting conciseness instruction and retrying...",
                    output_length_retries,
                    output_length_retry_limit,
                )
                current_messages = [dict(m) for m in current_messages]
                if (
                    current_messages
                    and current_messages[-1].get("role") == "user"
                    and _CONCISENESS_INSTRUCTION in current_messages[-1].get("content", "")
                ):
                    logger.info(
                        "Conciseness instruction already present. Retrying as-is."
                    )
                else:
                    current_messages.append(
                        {"role": "user", "content": _CONCISENESS_INSTRUCTION}
                    )
                continue

            if _is_output_tpm_error(exc):
                retry_after = _extract_retry_after(exc)
                otpm_floor = max(wait, 10.0)
                sleep_time = retry_after if retry_after else otpm_floor
                sleep_time = min(sleep_time, max_wait)
                logger.warning(
                    "Output Tokens Per Minute (OTPM) limit hit (attempt %d/%d). "
                    "Sleeping %.1fs... [Retry-After header: %s]",
                    attempt,
                    max_retries,
                    sleep_time,
                    f"{retry_after}s" if retry_after else "not provided",
                )
                time.sleep(sleep_time)
                wait = min(wait * backoff_factor, max_wait)
                continue

            if _is_context_length_error(exc):
                context_retries += 1
                if context_retries > context_retry_limit:
                    logger.error(
                        "Context still too long after %d truncations. Giving up.",
                        context_retries - 1,
                    )
                    raise
                logger.warning(
                    "Context length error (attempt %d/%d). Truncating...",
                    context_retries,
                    context_retry_limit,
                )
                current_messages = truncate_context(
                    current_messages, model_name, truncation_strategy
                )
                continue
            if _is_rate_limit_error(exc):
                retry_after = _extract_retry_after(exc)
                sleep_time = retry_after if retry_after else wait
                sleep_time = min(sleep_time, max_wait)
                logger.warning(
                    "Rate limit hit (attempt %d/%d). Sleeping %.1fs...",
                    attempt,
                    max_retries,
                    sleep_time,
                )
                time.sleep(sleep_time)
                wait = min(wait * backoff_factor, max_wait)
                continue
            if _is_transient_error(exc):
                if attempt >= max_retries:
                    logger.error(
                        "Transient error persisted after %d retries. Giving up. Error: %s",
                        max_retries, exc,
                    )
                    raise
                logger.warning(
                    "Transient error (attempt %d/%d). Retrying in %.1fs...",
                    attempt,
                    max_retries,
                    wait,
                )
                time.sleep(wait)
                wait = min(wait * backoff_factor, max_wait)
                continue

            logger.error(
                "Non-retryable error on attempt %d: [%s] %s",
                attempt, type(exc).__name__, exc,
            )
            raise
    logger.error(
        "LLM call failed: exhausted all %d retries (last error type was likely rate-limit).",
        max_retries,
    )
    raise RuntimeError(f"LLM call failed after {max_retries} retries.")

#  RATE-LIMITED MODEL WRAPPER
class RateLimitedModel:
    def __init__(
        self,
        base_model: BaseChatModel,
        requests_per_minute: int = 500,
        tokens_per_minute: int = 200_000,
        output_tokens_per_minute: Optional[int] = None,
        max_retries: int = 5,
        initial_wait: float = 2.0,
    ):
        self._base = base_model
        self._max_retries = max_retries
        self._initial_wait = initial_wait
        self._model_name = getattr(base_model, "model_name", "") or getattr(
            base_model, "model", "unknown"
        )

        self._rate_limiter = InMemoryRateLimiter(
            requests_per_second=requests_per_minute / 60.0,
            check_every_n_seconds=0.1,
            max_bucket_size=max(10, requests_per_minute // 6),
        )

        self._output_tpm_limiter: Optional[OutputTokenRateLimiter] = None
        if output_tokens_per_minute is not None and output_tokens_per_minute > 0:
            self._output_tpm_limiter = OutputTokenRateLimiter(output_tokens_per_minute)
            logger.info(
                "OTPM limiter enabled for model '%s': %d output tokens/min.",
                self._model_name, output_tokens_per_minute,
            )

        if hasattr(self._base, "rate_limiter"):
            self._base = self._base.bind(rate_limiter=self._rate_limiter)

    def with_structured_output(self, schema, **kwargs):
        inner = self._base.with_structured_output(schema, **kwargs)
        return _StructuredInvoker(
            inner,
            rate_limiter=self._rate_limiter,
            model_name=self._model_name,
            max_retries=self._max_retries,
            initial_wait=self._initial_wait,
            output_tpm_limiter=self._output_tpm_limiter,
        )
    def __getattr__(self, name):
        return getattr(self._base, name)
class _StructuredInvoker:
    def __init__(self, inner, *, rate_limiter, model_name, max_retries, initial_wait,
                 output_tpm_limiter=None):
        self._inner = inner
        self._rate_limiter = rate_limiter
        self._model_name = model_name
        self._max_retries = max_retries
        self._initial_wait = initial_wait
        self._output_tpm_limiter = output_tpm_limiter

    def invoke(self, messages, **kwargs):
        self._rate_limiter.acquire()
        return safe_invoke(
            self._inner,
            messages,
            model_name=self._model_name,
            max_retries=self._max_retries,
            initial_wait=self._initial_wait,
            output_tpm_limiter=self._output_tpm_limiter,
        )
