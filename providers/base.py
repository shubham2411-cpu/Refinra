class ProviderError(RuntimeError):
    """Sanitized provider failure; never contains request headers or API keys."""

    def __init__(self, provider: str, message: str, status_code: int | None = None):
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code


def extract_text_response(data: dict, provider: str) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") for part in content
                if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            raise ValueError("empty content")
        return content.strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderError(provider, "Provider returned an unreadable response.") from exc
