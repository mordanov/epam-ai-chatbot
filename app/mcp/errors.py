class ProviderUnavailableError(Exception):
    """The MCP provider has no live session."""


class ToolTimeoutError(Exception):
    """A tool call exceeded its time limit."""


class ToolExecutionError(Exception):
    """A tool call failed; the message is safe to show to the model."""
