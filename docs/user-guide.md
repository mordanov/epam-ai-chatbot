# Weather and news chatbot user guide

Purpose: This guide explains what the chatbot does and how a user works with it.

Prerequisites:

- You have the address of the application from your administrator.
- You use a current web browser.

## Overview

The chatbot answers questions about the weather and the latest news. It also answers general questions.
An AI assistant reads your question. It then asks external weather and news providers for data when it needs them.

The planned public address is `https://agentic-ai-epam-chatbot.miveralta.ru`. The administrator confirms when this address is active.

## Main features

- Ask for the weather in a city. The assistant uses live forecast data.
- Ask for the latest news on a topic. The assistant uses live news headlines.
- Ask for weather and news in one message.
- Ask a general question. The assistant answers without live data.
- See weather as a card with current values, an hourly strip and a daily forecast. Only values that the provider returned are shown.
- See news as cards with the headline, publisher, date and a **Read article** link.
- Open **Agent activity** under an answer to see which tools ran, their status and duration.
- Open **Evaluation** in the header to see Tool Selection Accuracy and the groundedness status.
- Keep several conversations and open an earlier one.

## Getting started

Prerequisites:

- The administrator started the application.

1. Open the address in your browser.
2. Read the empty chat screen.
3. Type a question in the message field.
4. Select **Send** or press Enter.

The application has no user accounts and no sign-in.

## Installation or account setup

The application needs no installation on your device. You use it in a browser.

Ask the administrator for the address. The administrator sets up the server. See the [deployment and administration guide](deployment-administration-guide.md).

## User workflows

### Ask a question

Prerequisites:

- The chat screen is open.

1. Type your question in the message field.
2. Press Shift and Enter to add a new line.
3. Select **Send** or press Enter.
4. Wait for the answer. The assistant can need several seconds when it reads live data.
5. Open the source links under the answer to read the original information.

Example questions:

- What is the weather in Malaga today?
- Will it rain tomorrow in Madrid?
- What are the latest technology news?
- Give me the weather in Malaga and the latest news about AI.
- Explain what MCP is.

### Start a new conversation

Prerequisites:

- The chat screen is open.

1. Select **New chat**.
2. Type your first question.

The first message becomes the title of the conversation.

### Open or delete an earlier conversation

Prerequisites:

- You have at least one earlier conversation.

1. Find the conversation in the list.
2. Select it to read the messages.
3. To remove it, select the delete action.

WARNING: Delete removes the conversation and all of its messages. You cannot undo this action.

## Commands and interface elements

| Element | What it does |
|---|---|
| Message field | Holds your question. Enter sends it. Shift and Enter add a new line. |
| **Send** | Sends the question to the assistant. |
| **New chat** | Starts a separate conversation. |
| Conversation list | Shows earlier conversations. Select one to open it. |
| Delete action | Removes one conversation and its messages. |
| Agent activity | Collapsed list of tool calls for one answer: tool, server, status and duration. |
| Evaluation snapshot | Shows the latest evaluation run. It is not a score for the answer above it. |
| **Evaluation** (header) | Opens the dashboard. **Run evaluation** starts a deterministic run on recorded fixtures. A new run is blocked for 60 seconds after the last one. |
| Source links | Open the original weather or news page in a new tab. |

## Settings

### Language

Use the language list in the header to select English, Russian or Spanish. The first visit uses the language of your browser. If your browser language is not one of these three, the interface uses English. The application remembers your choice in this browser.

The language changes all interface text and all new answers from the assistant. Earlier answers keep their original language. Article titles, article summaries and the evaluation questions come from outside sources. The application does not translate them.

The look follows the light or dark mode of your browser.

## Common errors

| Message or symptom | Cause | What to do |
|---|---|---|
| The assistant service is unavailable | The AI service cannot be reached. | Wait a minute and try again. Tell the administrator if it continues. |
| A data provider is unavailable | The weather or news provider does not answer. | Try again later. The assistant can still answer general questions. |
| The request took too long | The answer needed more time than the limit. | Ask a shorter or simpler question. |
| The conversation was not found | Someone deleted it. | Start a new chat. |
| The message is empty or too long | The text is blank or has more than 4000 characters. | Shorten the text and send it again. |
| The page does not load | The application is not available. | Tell the administrator. |

## FAQ

**Can I trust the forecast for safety decisions?**
No. Use the official weather service for warnings and emergencies.

**Why does the assistant say it cannot get live data?**
A provider can be down or return no result. The assistant must not invent a forecast or an article. It tells you instead.

**Why can a news date differ from today?**
The provider sets the publication date. It can be earlier than the time of your question.

**Does the application store my data?**
Yes. It stores your messages and the answers in its database. Do not enter passwords, payment data or other sensitive personal data.

**Where does my question go?**
The application sends your question and recent messages to the AI service. It also sends tool requests, such as a city name, to the weather and news providers.

**Who do I contact for help?**
Contact the administrator who gave you the address.

## Topics owned by other documents

- Installation, configuration and operation: see the [deployment and administration guide](deployment-administration-guide.md).
- Changing the code: see the [contribution guide](contribution-guide.md).
- Terms: see the [glossary](glossary.md).
