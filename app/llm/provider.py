import os
from contextlib import contextmanager
from contextvars import ContextVar

from dotenv import load_dotenv

load_dotenv()

KEY_NAMES = {"groq": "GROQ_API_KEY", "gemini": "GOOGLE_API_KEY"}


class LLMError(Exception):
    """A readable error that never contains the API key."""


# Set for one run by the API, so a user's key reaches every LLM call
# without ever being part of State.
_credentials: ContextVar[tuple] = ContextVar("llm_credentials", default=(None, None))


@contextmanager
def use_credentials(api_key: str | None = None, provider: str | None = None):
    token = _credentials.set((api_key, provider))
    try:
        yield
    finally:
        _credentials.reset(token)


def select_provider(api_key: str | None = None, provider: str | None = None):
    """Return (provider, model, key). A key given by the user wins over .env."""
    if api_key is None and provider is None:
        api_key, provider = _credentials.get()
    order = os.getenv("LLM_PROVIDER_ORDER", "groq,gemini,ollama").split(",")
    order = [name.strip().lower() for name in order if name.strip()]
    if provider:
        order = [provider.lower()]
    elif api_key:
        # A user key with no provider named belongs to the first cloud provider.
        order = [name for name in order if name in KEY_NAMES][:1] or ["groq"]

    models = {
        "groq": os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b",
        "gemini": os.getenv("GEMINI_MODEL"),
        "ollama": os.getenv("OLLAMA_MODEL"),
    }
    for name in order:
        key = api_key or os.getenv(KEY_NAMES.get(name, ""))
        if models.get(name) and (name == "ollama" or key):
            return name, models[name], key

    raise LLMError(
        "No LLM is configured. Put GROQ_API_KEY in .env, or set GOOGLE_API_KEY "
        "with GEMINI_MODEL, or set OLLAMA_MODEL for a local model."
    )


def _build_client(name: str, model: str, key: str | None):
    if name == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(model=model, api_key=key, temperature=0, max_retries=3)
    if name == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model, google_api_key=key, temperature=0, max_retries=3
        )
    from langchain_ollama import ChatOllama

    return ChatOllama(model=model, temperature=0)


def generate(
    system: str, user: str, api_key: str | None = None, provider: str | None = None
) -> str:
    name, model, key = select_provider(api_key, provider)
    try:
        client = _build_client(name, model, key)
        response = client.invoke([("system", system), ("human", user)])
    except Exception as error:
        message = str(error)
        if key:
            message = message.replace(key, "***")
        raise LLMError(f"{name} ({model}) failed: {message}") from None

    content = response.content
    if isinstance(content, list):
        content = "".join(
            part if isinstance(part, str) else part.get("text", "") for part in content
        )
    return content
