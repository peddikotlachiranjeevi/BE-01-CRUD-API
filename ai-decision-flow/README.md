# BE-09 — AI Decision Flow

A visual AI workflow builder built with Next.js, React Flow, OpenAI and Inngest.

Users can create decision workflows, connect YES/NO branches, execute decisions with an AI model, and monitor workflow progress and logs.

## Features

- Visual workflow editor powered by React Flow.
- Decision nodes with editable AI prompts.
- Outcome nodes with configurable results.
- YES/NO connections between nodes.
- AI decisions through the OpenAI SDK and OpenRouter.
- Background execution using Inngest.
- Live workflow status and execution logs.
- Save and load workflows locally.
- JSON workflow import and export.
- Animated workflow connections and styled nodes.
- Error handling, retry support and cycle protection.

## Technology Stack

- Next.js 16
- React 19
- TypeScript
- React Flow (`@xyflow/react`)
- Inngest
- OpenAI SDK
- Zod
- Tailwind CSS
- shadcn/ui
- Lucide React

## Requirements

- Node.js 20.9 or newer
- npm
- OpenRouter API key
- Inngest CLI

## Installation

Install dependencies:

```bash
npm install
```

Create `.env.local` using `.env.example` and configure your API key.

Example:

```env
INNGEST_DEV=1
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=openrouter/free
OPENAI_API_KEY=your_private_api_key
```

Never commit `.env.local` or expose your API key.

## Run Locally

Terminal 1 — Start Next.js:

```bash
npm run dev
```

Terminal 2 — Start Inngest:

```bash
npx inngest-cli@latest dev -u http://127.0.0.1:3000/api/inngest
```

Open the application:

http://localhost:3000

Open the Inngest dashboard:

http://localhost:8288

## Workflow Execution

1. Create or edit decision and outcome nodes.
2. Add YES and NO connections.
3. Configure the decision prompt.
4. Select the starting decision.
5. Click Run Workflow.
6. Inngest receives the workflow event.
7. The AI returns YES or NO.
8. The workflow follows the matching edge.
9. Execution logs and final status are available through the status API.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET/POST/PUT | `/api/inngest` | Inngest integration |
| POST | `/api/workflows/execute` | Start a workflow |
| GET | `/api/workflows/status/[runId]` | Retrieve workflow status |

## Verification

TypeScript check:

```bash
npx tsc --noEmit
```

Production build:

```bash
npm run build
```

## Project Structure

```text
ai-decision-flow/
├── app/
│   ├── api/
│   │   ├── inngest/
│   │   └── workflows/
│   ├── globals.css
│   ├── layout.tsx
│   ├── page.tsx
│   └── workflow-editor.tsx
├── components/
│   └── ui/
├── lib/
│   ├── inngest/
│   └── run-store.ts
├── data/
│   └── runs/
├── prompts/
├── .env.example
├── package.json
└── README.md
```

## Execution Evidence

The initial live workflow execution completed successfully.

- AI decision: NO
- Decision node: Support request?
- Selected branch: NO
- Outcome node: Sales Team
- Final result: Route to Sales Team
- Run status: completed
- Execution log entries: 2

The local production build and TypeScript checks passed.

## Notes

The local run store uses JSON files in `data/runs/` for this assignment demonstration. For production deployment, use durable shared storage such as a database.

Inngest's local development server is used for local workflow execution.
