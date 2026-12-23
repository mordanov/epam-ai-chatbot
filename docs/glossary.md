# Glossary

| Term | Definition |
|---|---|
| Agent | The LLM-driven component that interprets a request and chooses tools. |
| Agent orchestrator | Backend code that runs the model/tool execution loop. |
| MCP | Model Context Protocol; a standard for exposing tools and context to AI applications. |
| MCP server | External process/service that exposes tools through MCP. |
| MCP client | Backend component that connects to an MCP server and invokes its tools. |
| Tool | A callable operation exposed by an MCP server and presented to the LLM as a function. |
| Tool category | Application-level grouping used for evaluation: `weather`, `news`, or `none`. |
| Tool Selection Accuracy | Share of evaluation cases whose actual tool-category set exactly matches the expected set. |
| Groundedness | Whether factual claims in an answer are supported by retrieved data. |
| Conversation | One chat session and its messages. |
| Source attribution | A link or label that identifies the external source used in an answer. |
| Responses API | OpenAI API used to generate responses and request function/tool calls. |
| Streamable HTTP | MCP transport for communicating with a remote MCP server over HTTP. |
| DNS | Domain Name System; maps the configured hostname to a network destination. |
| Reverse proxy | Ingress service that terminates HTTPS and forwards requests to the application. |
| Allowlist | Comma-separated tool names that the backend may expose to the model for one provider. |
| Recorded decision | A stored model tool-call choice used by the deterministic evaluation instead of a live model. |
| News MCP server | The MCP server in `news_mcp/` that reads public RSS feeds. |
| Namespaced tool | A tool name with a provider prefix, such as `weather__openmeteo_get_forecast`. |

**Interface language** — The language that the user selects in the header. It applies to interface text and to new assistant answers.

**Agent activity** — Collapsed section under an answer that lists the real tool calls of that turn.

**Evaluation snapshot** — Footer under an answer that shows the latest evaluation run. It is not a score for that answer.
