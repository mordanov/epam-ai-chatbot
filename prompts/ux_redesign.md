# Frontend UI/UX Redesign — Weather & News AI Assistant

## Objective

Redesign the existing frontend of the Weather & News AI Assistant into a polished, modern, responsive AI chatbot suitable for an EPAM technical assignment demonstration.

The application is already implemented and deployed:

https://agentic-ai-epam-chatbot.miveralta.ru/

There is no authentication. The application is publicly accessible.

The goal is to improve the user experience and make the Agent Orchestration, MCP integration, and Evaluation capabilities clearly visible to a reviewer.

**This is an enhancement of an existing application, not a rewrite.**

## 1. First: inspect the existing implementation

Before making changes:

1. Inspect the existing repository structure and frontend implementation.
2. Read `CLAUDE.md`, README, architecture documentation, SRS, ADRs, evaluation documentation, and relevant project standards.
3. Inspect the existing API contracts, response models, evaluation implementation, and persisted evaluation results.
4. Understand how the frontend currently receives:
   - Assistant responses.
   - Weather data.
   - News articles.
   - Source references.
   - MCP tool execution information.
   - Evaluation results, if available.
5. Identify which UI elements can be implemented using existing API responses and which require small backend additions.

Do not assume API response schemas. Inspect the actual implementation.

Follow the existing project standards and skills from the user's skills repository. Do not copy, overwrite, or modify shared skills or standards.

## 2. Technical constraints

- Keep the existing Vanilla JavaScript frontend.
- No React, Vue, Angular, or frontend build system.
- Keep existing backend architecture and technology stack.
- Do not replace the agent orchestrator or MCP integration.
- Do not change the underlying weather/news business logic.
- Preserve existing API compatibility whenever possible.
- Reuse existing CSS and JavaScript where reasonable.
- Avoid introducing unnecessary dependencies.
- Keep all configuration in `.env`.
- Do not introduce authentication.
- Do not hardcode API results, evaluation scores, or example data into production UI.
- Do not use mock evaluation results to make the dashboard look populated.

Small backend/API additions are allowed only when genuinely necessary to expose existing evaluation results or provide structured information to the frontend.

If backend changes are needed, keep them minimal and backward-compatible.

## 3. Visual direction

Create a clean, modern AI assistant interface.

Design principles:

- Minimalist, professional appearance.
- Light theme by default.
- Neutral background and restrained accent colors.
- Clear typography and spacing.
- Rounded cards with subtle borders.
- Consistent icons.
- Responsive layout for desktop, tablet, and mobile.
- Avoid excessive gradients, animations, shadows, and decorative elements.
- Avoid an overly generic AI-generated dashboard appearance.

The interface should feel like a small, finished SaaS product rather than a developer console.

## 4. Main application layout

Implement the following structure.

### Header

Display:

- Application name: Weather & News Assistant.
- Small description: AI-powered weather and news assistant.
- Application status indicator.
- Evaluation navigation item or button.

Keep the header compact.

### Main chat area

The chat should be the primary interface.

Requirements:

- User messages aligned to the right.
- Assistant messages aligned to the left.
- Clear distinction between user and assistant messages.
- Proper Markdown rendering where appropriate.
- Links must be clickable.
- Long responses must remain readable.
- Support multiple messages in a conversation.
- Keep the latest message visible when appropriate.

### Initial empty state

When the user opens the application without a conversation, show:

Title:
"Good afternoon!"

Description:
"Ask me about weather or the latest news."

Provide clickable example prompts:

- What's the weather in Málaga today?
- Will it rain in London tomorrow?
- Show me today's technology news.
- Give me the latest AI news.

Use examples only as suggested queries. Do not display fabricated results.

### Message input

Implement a modern chat input fixed at the bottom of the chat area.

Requirements:

- Multiline input.
- Send button.
- Enter sends the message.
- Shift+Enter inserts a newline.
- Disable sending while a request is being submitted.
- Prevent accidental duplicate submissions.
- Clear input after successful submission.
- Preserve the existing backend request flow.

Include a short disclaimer at the bottom:
"AI-generated responses may contain inaccuracies."

## 5. Weather response presentation

Replace plain-text weather output with structured weather cards.

The weather response should be visually organized into:

### Location and current conditions

Display, when available:

- City and country.
- Current temperature.
- Weather condition and icon.
- Feels-like temperature.
- Humidity.
- Wind speed.
- Precipitation.

Only display fields actually returned by the weather provider.

Do not invent missing values.

### Hourly forecast

When hourly forecast data is available, show a horizontally scrollable sequence of compact hourly cards.

Each card can display:

- Time.
- Weather icon.
- Temperature.
- Precipitation probability or amount, if available.

### Daily forecast

When multiple forecast days are returned, show a compact daily forecast.

### Weather sources

Display the provider/source in a compact footer.

Do not expose raw API payloads to ordinary users.

Important:
- Preserve units returned by the API or use the existing application's unit configuration.
- Handle missing and null values gracefully.
- Distinguish between current conditions and forecast values.
- Use the correct timezone for displayed dates and times.

## 6. News response presentation

Replace the current numbered text list and long RSS URLs with individual news cards.

Each card should contain:

- Headline.
- Publisher/source.
- Publication date and time.
- Short description or summary, if available.
- "Read article" link.

Requirements:

- The headline should also open the article.
- Prefer the original article URL when available.
- If only a Google News RSS redirect URL is available, use it as a fallback.
- Never display the full URL as ordinary text.
- Handle missing descriptions and publication dates.
- Make cards responsive.
- Use a compact layout that allows several articles to be scanned quickly.

Add an appropriate section heading such as:
"Latest Technology News".

Do not invent summaries or publication dates.

## 7. Agent activity — show how the agent works

Agent Orchestration and MCP integration are important parts of this assignment.

Do not hide this functionality completely.

Instead, introduce a collapsible section called:

"Agent activity"

It should show actual tool execution information returned by the backend.

For example:

- `weather: openmeteo_search_locations` — Success
- `weather: openmeteo_get_forecast` — Success
- `news: search_articles` — Success

Use the real tool names and execution statuses. Do not hardcode these examples.

When possible, display:

- Tool name.
- MCP server.
- Execution status.
- Execution duration.
- Error information in a user-friendly form.

The section should be collapsed by default.

When a tool fails, display a meaningful error state without exposing stack traces, secrets, or internal exception details.

The purpose is to let an evaluator inspect the agent's behavior without overwhelming ordinary users.

## 8. Evaluation — important assignment requirement

Evaluation is a core part of the assignment and must be visible in the application.

Do not treat evaluation as an invisible backend-only feature.

Implement a dedicated Evaluation view or dashboard accessible from the application header.

Also display a compact evaluation summary in assistant response footers, when a valid evaluation report is available.

### 8.1 Tool Selection Accuracy

The project uses exact-set Tool Selection Accuracy.

Use the existing evaluation implementation and dataset as the source of truth.

The metric is:

`Tool Selection Accuracy = Correct test cases / Total test cases × 100%`

A test case is correct only when the set of actual selected tool names exactly matches the expected set of tool names.

Both missing and unexpected tools make the test case incorrect.

Display:

- Accuracy percentage.
- Number of correct test cases.
- Total number of test cases.
- Number of failed cases.
- Target: 90%.
- Pass/fail status against the target.

Example of the desired presentation (illustrative values only):

**Tool Selection Accuracy**

95%

19 / 20 test cases passed

Target: ≥ 90%

<Progress bar>

This is an example of presentation only. Never hardcode these values.

The frontend must obtain actual values from the latest evaluation run.

### 8.2 Groundedness

The project includes a groundedness evaluation rubric and a sample of 10 answers.

Read the existing `evaluation/groundedness-rubric.md` and evaluation implementation before designing this section.

Preserve the existing rubric and scoring methodology.

Display, where supported by the actual evaluation output:

- Number of reviewed answers.
- Number of answers passing the rubric.
- Number of answers failing the rubric.
- Average score, if the rubric defines a numerical score.
- Individual evaluation results.
- Short explanations of failed criteria.

Example of the desired presentation (illustrative values only):

**Groundedness Evaluation**

8 / 10 answers passed

80% pass rate

Average score: [calculated from actual rubric]

Do not invent a scoring scale or redefine the rubric.

If the current implementation produces qualitative assessments rather than numerical scores, display the qualitative results instead of inventing numbers.

### 8.3 Evaluation calculations and transparency

The evaluation UI must show the calculations, not just percentages.

For example:

`19 / 20 × 100 = 95%`

For groundedness:

`8 / 10 × 100 = 80%`

Use actual values from the evaluation report.

Show the evaluation run metadata when available:

- Run timestamp.
- Dataset/version.
- Number of test cases.
- Evaluation status.
- Duration.

Clearly distinguish between:

1. Tool Selection Accuracy — calculated across the evaluation test dataset.
2. Groundedness — calculated using the existing groundedness review methodology.
3. Individual assistant responses — not automatically assigned benchmark accuracy scores.

**Important:** Do not claim that a particular live chat response has 95% Tool Selection Accuracy. That metric belongs to the evaluation dataset, not to an individual response.

### 8.4 Evaluation in assistant responses

When an evaluation report is available, add a small, unobtrusive section below the assistant response:

"Evaluation snapshot"

- Tool Selection Accuracy: [latest actual percentage]
- Groundedness: [latest actual result, if available]
- Evaluation run: [timestamp]

This should be a reference to the latest completed evaluation run, not a fabricated per-response score.

Make the section expandable or link it to the full Evaluation view.

If there is no completed evaluation report, do not show fake values. Display:

"No evaluation results available yet."

If the evaluation is stale, show its timestamp so users can distinguish old results from current ones.

### 8.5 Running evaluation

Inspect the existing evaluation workflow.

If the project already has an API endpoint or command for running evaluations, integrate it into the Evaluation view.

Provide a "Run evaluation" action only if it can be implemented safely using the existing evaluation framework.

When triggered:

- Show a loading state.
- Prevent duplicate runs.
- Display progress if supported.
- Refresh the dashboard after completion.
- Display the actual report.
- Show a clear error if the evaluation fails.

Do not implement a separate evaluation algorithm in JavaScript.

All metric calculations must use the backend evaluation results or a shared, well-defined evaluation implementation.

Do not silently substitute mock results when the evaluation backend is unavailable.

## 9. Sources and citations

Keep sources visible, but compact.

For weather responses:
- Display the weather provider.

For news responses:
- Display the publisher for each article.
- Make article links accessible.

Do not mix technical MCP execution logs with user-facing source references.

They serve different purposes.

## 10. Loading, error, and empty states

Implement polished states for:

### Loading

Show a subtle assistant loading indicator.

If actual tool execution progress is available, display informative messages such as:

- Finding the requested location...
- Retrieving weather forecast...
- Searching news sources...

Do not simulate progress that is not actually happening.

### Errors

Display friendly messages with a retry option where appropriate.

Do not expose:
- Python tracebacks.
- Internal exception messages.
- API keys.
- Environment variables.
- Internal server details.

### Empty results

Handle cases where:
- No news articles are returned.
- No weather data is available.
- A city cannot be resolved.
- An MCP server is unavailable.
- An evaluation report does not exist.

## 11. Responsive design

Ensure the application works well on:

- Desktop browsers.
- Tablets.
- Mobile browsers.

On mobile:

- Use the full available width.
- Keep the input accessible.
- Avoid horizontal page scrolling.
- Make hourly forecasts horizontally scrollable.
- Stack weather cards and news cards appropriately.
- Keep evaluation metrics readable.

## 12. Accessibility and usability

Implement:

- Semantic HTML.
- Keyboard-accessible controls.
- Visible focus states.
- Appropriate ARIA labels where needed.
- Sufficient color contrast.
- Meaningful button labels.
- Accessible status indicators.

Avoid relying on color alone to communicate success or failure.

## 13. Testing and quality

After implementation:

1. Run existing backend tests.
2. Run existing frontend tests, if available.
3. Add or update tests for any changed frontend behavior.
4. Verify the existing API contract has not been unintentionally broken.
5. Verify weather rendering with actual available data.
6. Verify news rendering with actual available data.
7. Verify missing/null fields.
8. Verify tool activity rendering.
9. Verify Evaluation dashboard calculations against the backend evaluation report.
10. Verify the 90% Tool Selection Accuracy threshold presentation.
11. Verify groundedness results follow the existing rubric.
12. Verify no fake evaluation results are displayed.
13. Verify mobile layout.
14. Run all existing linting, formatting, and type-checking commands.

Do not modify evaluation test expectations simply to make the UI show passing results.

## 14. Deployment restrictions

The application is already deployed.

Do not:

- Modify shared VPS infrastructure.
- Modify Nginx configuration.
- Change DNS.
- Restart production services.
- Deploy changes to the public hostname.
- Perform destructive Docker operations.

Prepare the frontend changes locally and document the deployment steps.

Any production deployment requires explicit approval.

## 15. Final deliverables

Complete the implementation, not just a design proposal.

Provide:

1. Updated frontend implementation.
2. Minimal backend changes, if required for evaluation data exposure.
3. Updated tests.
4. Updated documentation where necessary.
5. A concise summary of UI/UX changes.
6. A list of changed files.
7. Instructions for running the updated application locally.
8. Instructions for accessing and running the Evaluation dashboard.
9. Any limitations or missing functionality.

Include actual evaluation results only if they were successfully obtained.

## 16. Working approach

Treat this as one continuous implementation task.

Do not stop after producing a plan, wireframe, or skeleton.

Inspect the existing implementation, make the changes, run the tests, fix issues, and provide the completed result in one execution.

If a required integration is unavailable, implement the best compatible behavior using the existing architecture, document the limitation, and continue with the rest of the work.

Do not ask for intermediate approval.

**Definition of done:** The application looks and behaves like a polished AI assistant, weather and news responses are visually structured, Agent Activity is inspectable, and Evaluation results are transparently presented with correctly calculated metrics based on real evaluation data.