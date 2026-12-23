# User Guide

## Purpose

Weather & News AI Chatbot answers questions about weather and current news. It uses an AI assistant and external information tools.

## Open the application

Open `https://agentic-ai-epam-chatbot.miveralta.ru` after the administrator confirms DNS, HTTPS and deployment are active. During local development, use the URL shown by Docker Compose or the README.

## Ask a question

1. Enter a question in the message field.
2. Select **Send** or press Enter (Shift+Enter inserts a new line).
3. Wait for the assistant response.
4. Open source links to read the original information.

Example questions:

- What is the weather in Malaga today?
- Will it rain tomorrow in Madrid?
- What are the latest technology news?
- Give me the weather in Malaga and the latest news about AI.
- Explain what MCP is.

## Conversations

Use the conversation list to open an earlier conversation. Select **New chat** to start a separate conversation. Select the delete action to remove a conversation and its messages.

## Sources and limitations

Weather and news depend on external providers. A provider can be unavailable or return no results. The assistant must say when it cannot retrieve live information. It must not invent a forecast, article, date or URL. News publication dates can differ from retrieval dates.

The assistant is not a substitute for official weather warnings or emergency information. Check the relevant official source for safety-critical decisions.

## Privacy

The MVP does not provide user accounts. Do not enter passwords, payment information or other sensitive personal data. Messages are stored in the application's PostgreSQL database. The application sends prompts and relevant conversation context to the configured OpenAI API and sends tool requests to the configured MCP providers.
