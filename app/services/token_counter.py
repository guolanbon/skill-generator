"""Token counting and text chunking utilities.

Uses tiktoken (cl100k_base encoding, compatible with most modern LLMs)
to accurately count tokens before sending to DeepSeek.
"""

from __future__ import annotations

import tiktoken

# cl100k_base is used by GPT-4 / GPT-3.5-turbo and is a good approximation
# for DeepSeek models that use similar BPE tokenization.
_ENCODING_NAME = "cl100k_base"
_encoder: tiktoken.Encoding | None = None

# Maximum tokens for the *input* content sent to DeepSeek in a single call.
MAX_INPUT_TOKENS = 100_000

# Overhead tokens reserved for system prompt + JSON structure in messages.
SYSTEM_PROMPT_RESERVE = 3_000

# Max tokens available for user-provided content (uploaded text + description).
MAX_CONTENT_TOKENS = MAX_INPUT_TOKENS - SYSTEM_PROMPT_RESERVE

# Target chunk size when splitting — leave room for the per-chunk prompt wrapper.
CHUNK_TARGET_TOKENS = 60_000

# Overlap between chunks to preserve context continuity.
CHUNK_OVERLAP_TOKENS = 500


def _get_encoder() -> tiktoken.Encoding:
    global _encoder
    if _encoder is None:
        _encoder = tiktoken.get_encoding(_ENCODING_NAME)
    return _encoder


def count_tokens(text: str) -> int:
    """Return the number of tokens in *text*."""
    return len(_get_encoder().encode(text))


def count_messages_tokens(messages: list[dict]) -> int:
    """Estimate total tokens in an OpenAI-style messages list.

    Follows the per-message overhead formula:
      every message: +4  (role/name tokens)
      reply priming:  +2
    """
    enc = _get_encoder()
    total = 0
    for msg in messages:
        total += 4  # per-message overhead
        for key, value in msg.items():
            total += len(enc.encode(str(value)))
    total += 2  # reply priming
    return total


def needs_chunking(text: str) -> bool:
    """Return True if *text* exceeds the safe single-call limit."""
    return count_tokens(text) > MAX_CONTENT_TOKENS


def split_into_chunks(text: str) -> list[str]:
    """Split *text* into token-bounded chunks with slight overlap.

    Each chunk is at most CHUNK_TARGET_TOKENS tokens. Consecutive chunks
    share CHUNK_OVERLAP_TOKENS of overlap so context is not lost at
    boundaries.

    Returns a list of plain-text chunks (always at least one element).
    """
    enc = _get_encoder()
    tokens = enc.encode(text)
    total = len(tokens)

    if total <= CHUNK_TARGET_TOKENS:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < total:
        end = min(start + CHUNK_TARGET_TOKENS, total)
        chunk_tokens = tokens[start:end]
        chunks.append(enc.decode(chunk_tokens))
        # Advance with overlap
        start = end - CHUNK_OVERLAP_TOKENS if end < total else total

    return chunks
