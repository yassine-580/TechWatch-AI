class GeminiQuotaExceeded(RuntimeError):
    """Raised when Gemini returns a quota or rate limit error."""

    def __init__(self, operation="unknown"):

        self.operation = operation

        super().__init__(
            f"Gemini quota or rate limit reached: {operation}"
        )


class GeminiBudgetExceeded(RuntimeError):
    """Raised when the local daily budget is exhausted."""

    def __init__(self, operation):

        self.operation = operation

        super().__init__(
            f"Daily Gemini budget exhausted: {operation}"
        )


class GeminiCooldownActive(GeminiQuotaExceeded):
    """Raised when an operation is temporarily blocked."""

    def __init__(self, operation, blocked_until):

        self.blocked_until = blocked_until

        super().__init__(operation=operation)
