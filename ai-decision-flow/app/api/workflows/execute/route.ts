import { NextResponse } from "next/server";
import { randomUUID } from "node:crypto";
import { z } from "zod";
import { inngest } from "@/lib/inngest/client";
import { writeRun } from "@/lib/run-store";

const schema = z.object({
  startNodeId: z.string(),
  nodes: z.array(z.object({
    id: z.string(),
    type: z.enum(["decision", "outcome"]),
    position: z.object({ x: z.number(), y: z.number() }),
    data: z.record(z.string(), z.unknown()),
  })).min(1).max(25),
  edges: z.array(z.object({
    id: z.string(),
    source: z.string(),
    target: z.string(),
    sourceHandle: z.string().nullable().optional(),
    label: z.string().optional(),
  })).max(50),
});

export async function POST(request: Request) {
  try {
    const parsed = schema.safeParse(await request.json());

    if (!parsed.success) {
      return NextResponse.json(
        { error: "Invalid workflow", details: parsed.error.issues },
        { status: 400 }
      );
    }

    const graph = parsed.data;
    const nodeIds = new Set(graph.nodes.map((node) => node.id));

    if (!nodeIds.has(graph.startNodeId)) {
      return NextResponse.json(
        { error: "Start node does not exist" },
        { status: 400 }
      );
    }

    for (const node of graph.nodes) {
      if (typeof node.data.label !== "string" || !node.data.label.trim()) {
        return NextResponse.json(
          { error: `Node ${node.id} needs a label` },
          { status: 400 }
        );
      }

      if (
        node.type === "decision" &&
        (typeof node.data.prompt !== "string" || !node.data.prompt.trim())
      ) {
        return NextResponse.json(
          { error: `Decision ${node.id} needs a prompt` },
          { status: 400 }
        );
      }
    }

    for (const edge of graph.edges) {
      if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
        return NextResponse.json(
          { error: "An edge references a missing node" },
          { status: 400 }
        );
      }
    }

    const runId = randomUUID();

    await writeRun({
      runId,
      status: "queued",
      logs: [],
      updatedAt: new Date().toISOString(),
    });

    await inngest.send({
      name: "workflow/run",
      data: {
        runId,
        graph,
        startNodeId: graph.startNodeId,
      },
    });

    return NextResponse.json({ runId, status: "queued" }, { status: 202 });
  } catch (error) {
    console.error("[BE-09] Workflow execution API failed:", error);

    return NextResponse.json(
      {
        error: error instanceof Error
          ? error.message
          : "Could not start workflow",
      },
      { status: 500 }
    );
  }
}
