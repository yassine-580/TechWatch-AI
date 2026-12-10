class GeminiQuotaExceeded(RuntimeError):
    """Raised when Gemini returns a quota or rate limit error."""

    def __init__(self, operation="unknown"):

        self.operation = operation

        super().__init__(
            f"Gemini quota or rate limit reached: {operation}"
        )
