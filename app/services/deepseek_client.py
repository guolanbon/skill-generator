from openai import AsyncOpenAI, OpenAIError

from app.config import settings

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if not settings.deepseek_api_key:
        raise ValueError("DeepSeek API key is not configured. Set DEEPSEEK_API_KEY in environment.")
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
    return _client


async def generate(messages: list[dict], temperature: float = 0.7, max_tokens: int = 8000) -> str:
    try:
        client = _get_client()
        response = await client.chat.completions.create(
            model=settings.deepseek_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""
    except OpenAIError as e:
        raise RuntimeError(f"DeepSeek/OpenAI API error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error calling DeepSeek client: {e}")
