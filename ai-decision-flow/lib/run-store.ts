import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

export type RunLog = {
  nodeId: string;
  nodeLabel: string;
  answer: string;
  message: string;
  timestamp: string;
};

export type RunRecord = {
  runId: string;
  status: "queued" | "running" | "completed" | "failed";
  activeNodeId?: string;
  logs: RunLog[];
  result?: string;
  error?: string;
  updatedAt: string;
};

const directory = path.join(process.cwd(), "data", "runs");

function filePath(runId: string) {
  if (!/^[a-zA-Z0-9_-]+$/.test(runId)) {
    throw new Error("Invalid run ID");
  }

  return path.join(directory, `${runId}.json`);
}

export async function writeRun(run: RunRecord) {
  await mkdir(directory, { recursive: true });
  run.updatedAt = new Date().toISOString();

  await writeFile(
    filePath(run.runId),
    JSON.stringify(run, null, 2),
    "utf8"
  );
}

export async function readRun(runId: string): Promise<RunRecord | null> {
  try {
    return JSON.parse(await readFile(filePath(runId), "utf8"));
  } catch {
    return null;
  }
}

export async function changeRun(
  runId: string,
  update: (run: RunRecord) => void
) {
  // Recover safely if the original run file is missing.
  const run: RunRecord = (await readRun(runId)) ?? {
    runId,
    status: "queued",
    logs: [],
    updatedAt: new Date().toISOString(),
  };

  update(run);
  await writeRun(run);

  return run;
}
