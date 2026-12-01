import OpenAI from "openai";
import { inngest } from "./client";
import { changeRun, type RunRecord } from "../run-store";

type FlowNode = {
  id: string;
  type: "decision" | "outcome";
  data: {
    label: string;
    prompt?: string;
    outcome?: string;
  };
};

type FlowEdge = {
  id: string;
  source: string;
  sourceHandle?: string | null;
  target: string;
  label?: string;
};

type Graph = {
  nodes: FlowNode[];
  edges: FlowEdge[];
};

function safeStepName(id: string) {
  return id.replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 60);
}

async function askAI(prompt: string): Promise<"YES" | "NO"> {
  const apiKey = process.env.OPENAI_API_KEY;
  if (!apiKey) throw new Error("OPENAI_API_KEY is not configured");

  const client = new OpenAI({
    apiKey,
    baseURL: process.env.OPENAI_BASE_URL || "https://openrouter.ai/api/v1",
    timeout: 20000,
    maxRetries: 0,
  });

  let lastError: unknown;

  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const response = await client.chat.completions.create({
        model: process.env.OPENAI_MODEL || "openrouter/free",
        temperature: 0,
        max_tokens: 5,
        messages: [
          {
            role: "system",
            content:
              "You are a binary decision engine. Follow the question only. Reply with exactly one word: YES or NO. Never add an explanation.",
          },
          { role: "user", content: prompt },
        ],
      });

      const answer = response.choices[0]?.message?.content?.trim().toUpperCase();
      if (answer !== "YES" && answer !== "NO") {
        throw new Error(`Model returned invalid decision: ${answer || "empty"}`);
      }

      console.log(JSON.stringify({
        event: "workflow_ai_decision",
        model: process.env.OPENAI_MODEL || "openrouter/free",
        inputTokens: response.usage?.prompt_tokens ?? 0,
        outputTokens: response.usage?.completion_tokens ?? 0,
        answer,
      }));

      return answer;
    } catch (error: any) {
      lastError = error;
      const status = error?.status;
      const retryable =
        !status ||
        status === 408 ||
        status === 429 ||
        status >= 500;

      if (!retryable || attempt === 2) break;
      await new Promise((resolve) =>
        setTimeout(resolve, 500 * 2 ** attempt),
      );
    }
  }

  throw lastError instanceof Error
    ? lastError
    : new Error("AI decision failed");
}

export const executeDecisionWorkflow = inngest.createFunction(
  {
    id: "execute-ai-decision-workflow",
    retries: 1,
    triggers: { event: "workflow/run" },
  },
  async ({ event, step }) => {
    const { runId, graph, startNodeId } = event.data as {
      runId: string;
      graph: Graph;
      startNodeId: string;
    };

    try {
      await step.run("mark-workflow-running", async () => {
        await changeRun(runId, (run) => {
          run.status = "running";
        });
      });

      const nodeMap = new Map(graph.nodes.map((node) => [node.id, node]));
      let currentId = startNodeId;
      const visited = new Set<string>();

      for (let index = 0; index < 20; index++) {
        const node = nodeMap.get(currentId);

        if (!node) throw new Error(`Node ${currentId} does not exist`);
        if (visited.has(currentId)) {
          throw new Error("Workflow cycle detected");
        }
        visited.add(currentId);

        if (node.type === "outcome") {
          await step.run(`finish-${safeStepName(node.id)}`, async () => {
            await changeRun(runId, (run) => {
              run.status = "completed";
              run.activeNodeId = node.id;
              run.result = node.data.outcome || node.data.label;
              run.logs.push({
                nodeId: node.id,
                nodeLabel: node.data.label,
                answer: "END",
                message: `Workflow reached: ${run.result}`,
                timestamp: new Date().toISOString(),
              });
            });
          });

          return { runId, status: "completed" };
        }

        const answer = await step.run(
          `decision-${safeStepName(node.id)}`,
          async () => {
            const result = await askAI(node.data.prompt || node.data.label);
            return result;
          },
        );

        await step.run(`log-${safeStepName(node.id)}`, async () => {
          await changeRun(runId, (run) => {
            run.activeNodeId = node.id;
            run.logs.push({
              nodeId: node.id,
              nodeLabel: node.data.label,
              answer,
              message: `${node.data.label}: AI returned ${answer}`,
              timestamp: new Date().toISOString(),
            });
          });
        });

        const edge = graph.edges.find(
          (item) =>
            item.source === node.id &&
            (item.sourceHandle?.toLowerCase() === answer.toLowerCase() ||
              item.label?.toUpperCase() === answer),
        );

        if (!edge) {
          throw new Error(`No ${answer} connection from ${node.data.label}`);
        }

        currentId = edge.target;
      }

      throw new Error("Workflow exceeded the 20-node execution limit");
    } catch (error) {
      await step.run("mark-workflow-failed", async () => {
        await changeRun(runId, (run) => {
          run.status = "failed";
          run.error =
            error instanceof Error ? error.message : "Workflow failed";
        });
      });

      return {
        runId,
        status: "failed",
        error: error instanceof Error ? error.message : "Workflow failed",
      };
    }
  },
);
