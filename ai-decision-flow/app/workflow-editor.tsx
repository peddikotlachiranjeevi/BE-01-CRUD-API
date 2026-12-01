"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  Handle,
  Position,
  addEdge,
  useNodesState,
  useEdgesState,
  MarkerType,
  type Node,
  type Edge,
  type Connection,
  type NodeTypes,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  Play, Plus, Save, FolderOpen, Download, Upload,
  Bot, GitBranch, CheckCircle2, XCircle, Loader2,
} from "lucide-react";

type DecisionData = {
  label: string;
  prompt: string;
  executionStatus?: string;
};

type OutcomeData = {
  label: string;
  outcome: string;
  executionStatus?: string;
};

type FlowNode = Node<DecisionData | OutcomeData>;

const initialNodes: FlowNode[] = [
  {
    id: "decision-1",
    type: "decision",
    position: { x: 100, y: 180 },
    data: {
      label: "Support request?",
      prompt: "Is this message a customer support request?",
    },
  },
  {
    id: "support",
    type: "outcome",
    position: { x: 500, y: 70 },
    data: { label: "Support Team", outcome: "Route to Support Team" },
  },
  {
    id: "sales",
    type: "outcome",
    position: { x: 500, y: 310 },
    data: { label: "Sales Team", outcome: "Route to Sales Team" },
  },
];

const initialEdges: Edge[] = [
  {
    id: "yes-edge",
    source: "decision-1",
    sourceHandle: "yes",
    target: "support",
    type: "smoothstep",
    label: "YES",
    animated: true,
    markerEnd: { type: MarkerType.ArrowClosed },
    style: { stroke: "#22c55e", strokeWidth: 2 },
  },
  {
    id: "no-edge",
    source: "decision-1",
    sourceHandle: "no",
    target: "sales",
    type: "smoothstep",
    label: "NO",
    animated: true,
    markerEnd: { type: MarkerType.ArrowClosed },
    style: { stroke: "#ef4444", strokeWidth: 2 },
  },
];

function DecisionNodeView({ data, selected }: any) {
  return (
    <div className={`flow-node decision-node ${selected ? "selected" : ""}`}>
      <Handle type="target" position={Position.Left} />
      <div className="node-kicker"><GitBranch size={13} /> AI DECISION</div>
      <div className="node-title">{data.label}</div>
      <div className="node-subtitle">{data.prompt}</div>
      <div className="node-outputs">
        <span className="yes-port">YES</span>
        <Handle
          type="source"
          id="yes"
          position={Position.Right}
          style={{ top: "64%", background: "#22c55e" }}
        />
        <span className="no-port">NO</span>
        <Handle
          type="source"
          id="no"
          position={Position.Right}
          style={{ top: "86%", background: "#ef4444" }}
        />
      </div>
      {data.executionStatus && (
        <div className="node-status">{data.executionStatus}</div>
      )}
    </div>
  );
}

function OutcomeNodeView({ data, selected }: any) {
  return (
    <div className={`flow-node outcome-node ${selected ? "selected" : ""}`}>
      <Handle type="target" position={Position.Left} />
      <div className="node-kicker"><CheckCircle2 size={13} /> OUTCOME</div>
      <div className="node-title">{data.label}</div>
      <div className="node-subtitle">{data.outcome}</div>
      {data.executionStatus && (
        <div className="node-status">{data.executionStatus}</div>
      )}
    </div>
  );
}

const nodeTypes: NodeTypes = {
  decision: DecisionNodeView,
  outcome: OutcomeNodeView,
};

function WorkflowCanvas() {
  const [nodes, setNodes, onNodesChange] = useNodesState<FlowNode>(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [selectedId, setSelectedId] = useState("decision-1");
  const [startNodeId, setStartNodeId] = useState("decision-1");
  const [execution, setExecution] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("Ready to build your AI workflow.");
  const [importInput, setImportInput] = useState<HTMLInputElement | null>(null);

  const selectedNode = nodes.find((node) => node.id === selectedId);
  const selectedData = selectedNode?.data as any;

  const onConnect = useCallback((connection: Connection) => {
    const branch = connection.sourceHandle?.toUpperCase() || "NEXT";
    setEdges((current) =>
      addEdge(
        {
          ...connection,
          id: crypto.randomUUID(),
          type: "smoothstep",
          animated: true,
          label: branch,
          markerEnd: { type: MarkerType.ArrowClosed },
          style: {
            stroke: branch === "YES" ? "#22c55e" :
              branch === "NO" ? "#ef4444" : "#64748b",
            strokeWidth: 2,
          },
        },
        current,
      ),
    );
  }, [setEdges]);

  const addDecision = () => {
    const id = `decision-${crypto.randomUUID().slice(0, 6)}`;
    const count = nodes.filter((node) => node.type === "decision").length + 1;
    setNodes((current) => [
      ...current,
      {
        id,
        type: "decision",
        position: { x: 120 + count * 45, y: 420 + count * 55 },
        data: {
          label: `Decision ${count}`,
          prompt: "Is the condition true?",
        },
      },
    ]);
    setSelectedId(id);
    setNotice("New decision node added.");
  };

  const addOutcome = () => {
    const id = `outcome-${crypto.randomUUID().slice(0, 6)}`;
    const count = nodes.filter((node) => node.type === "outcome").length + 1;
    setNodes((current) => [
      ...current,
      {
        id,
        type: "outcome",
        position: { x: 650, y: 420 + count * 65 },
        data: { label: `Outcome ${count}`, outcome: "Workflow completed" },
      },
    ]);
    setSelectedId(id);
    setNotice("New outcome node added.");
  };

  const updateSelected = (field: string, value: string) => {
    if (!selectedId) return;
    setNodes((current) =>
      current.map((node) =>
        node.id === selectedId
          ? ({ ...node, data: { ...node.data, [field]: value } } as FlowNode)
          : node,
      ),
    );
  };

  const saveWorkflow = () => {
    localStorage.setItem(
      "ai-decision-flow",
      JSON.stringify({ nodes, edges, startNodeId }),
    );
    setNotice("Workflow saved in this browser.");
  };

  const loadWorkflow = () => {
    const saved = localStorage.getItem("ai-decision-flow");
    if (!saved) {
      setNotice("No saved workflow found in this browser.");
      return;
    }
    try {
      const data = JSON.parse(saved);
      setNodes(data.nodes);
      setEdges(data.edges);
      setStartNodeId(data.startNodeId || data.nodes[0]?.id);
      setSelectedId(data.startNodeId || data.nodes[0]?.id);
      setNotice("Workflow loaded.");
    } catch {
      setNotice("Saved workflow file is invalid.");
    }
  };

  const exportWorkflow = () => {
    const blob = new Blob(
      [JSON.stringify({ nodes, edges, startNodeId }, null, 2)],
      { type: "application/json" },
    );
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "ai-decision-workflow.json";
    anchor.click();
    URL.revokeObjectURL(url);
    setNotice("Workflow JSON exported.");
  };

  const importWorkflow = async (file?: File) => {
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
        throw new Error("Invalid workflow format");
      }
      setNodes(data.nodes);
      setEdges(data.edges);
      setStartNodeId(data.startNodeId || data.nodes[0]?.id);
      setSelectedId(data.startNodeId || data.nodes[0]?.id);
      setNotice("Workflow imported successfully.");
    } catch {
      setNotice("Could not import that JSON workflow.");
    }
  };

  const runWorkflow = async () => {
    if (busy) return;
    setBusy(true);
    setExecution({ status: "queued", logs: [] });
    setNotice("Sending workflow to Inngest...");

    try {
      const response = await fetch("/api/workflows/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nodes, edges, startNodeId }),
      });

      const started = await response.json();
      if (!response.ok) throw new Error(started.error || "Could not start workflow");

      setNotice(`Workflow queued: ${started.runId}`);

      let finalState: any = null;

      for (let attempt = 0; attempt < 90; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 1200));

        const statusResponse = await fetch(
          `/api/workflows/status/${started.runId}`,
          { cache: "no-store" },
        );
        if (!statusResponse.ok) throw new Error("Could not read workflow status");

        const state = await statusResponse.json();
        setExecution(state);

        setNodes((current) =>
          current.map((node) => ({
            ...node,
            data: {
              ...node.data,
              executionStatus:
                node.id === state.activeNodeId ? "ACTIVE" :
                state.logs?.some((log: any) => log.nodeId === node.id) ? "DONE" : "",
            },
          })),
        );

        if (state.status === "completed" || state.status === "failed") {
          finalState = state;
          break;
        }
      }

      if (finalState?.status === "completed") {
        setNotice(`Workflow completed: ${finalState.result}`);
      } else if (finalState?.status === "failed") {
        setNotice(`Workflow failed: ${finalState.error}`);
      } else {
        setNotice("Workflow is still running. Check the Inngest dashboard.");
      }
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Workflow error");
    } finally {
      setBusy(false);
    }
  };

  const decisions = useMemo(
    () => nodes.filter((node) => node.type === "decision"),
    [nodes],
  );

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark"><GitBranch size={22} /></div>
          <div>
            <div className="brand-name">FlowPilot</div>
            <div className="brand-caption">AI DECISION WORKFLOWS</div>
          </div>
        </div>
        <div className="topbar-right">
          <span className="online-dot" />
          Local development
          <span className="version-tag">BE-09</span>
        </div>
      </header>

      <section className="hero">
        <div>
          <div className="eyebrow">VISUAL AUTOMATION STUDIO</div>
          <h1>Build an AI decision flow.</h1>
          <p>Connect intelligent decisions. Route work with YES or NO. Execute every step with Inngest.</p>
        </div>
        <button className="run-button" onClick={runWorkflow} disabled={busy}>
          {busy ? <Loader2 className="spin" size={17} /> : <Play size={17} />}
          {busy ? "Running..." : "Run workflow"}
        </button>
      </section>

      <section className="toolbar">
        <div className="tool-group">
          <button className="tool-button" onClick={addDecision}><Plus size={15} /> Decision</button>
          <button className="tool-button" onClick={addOutcome}><Plus size={15} /> Outcome</button>
          <span className="tool-separator" />
          <button className="tool-button" onClick={saveWorkflow}><Save size={15} /> Save</button>
          <button className="tool-button" onClick={loadWorkflow}><FolderOpen size={15} /> Load</button>
          <button className="tool-button" onClick={exportWorkflow}><Download size={15} /> Export</button>
          <button className="tool-button" onClick={() => importInput?.click()}><Upload size={15} /> Import</button>
          <input
            ref={setImportInput}
            type="file"
            accept=".json,application/json"
            hidden
            onChange={(event) => importWorkflow(event.target.files?.[0])}
          />
        </div>
        <div className="canvas-meta">{nodes.length} nodes · {edges.length} connections</div>
      </section>

      <section className="workspace">
        <div className="canvas-wrap">
          <div className="canvas-label"><span /> WORKFLOW CANVAS</div>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_, node) => setSelectedId(node.id)}
            fitView
            fitViewOptions={{ padding: 0.25 }}
            deleteKeyCode={["Backspace", "Delete"]}
            defaultEdgeOptions={{ type: "smoothstep" }}
          >
            <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#334155" />
            <Controls />
            <MiniMap nodeStrokeWidth={3} zoomable pannable />
          </ReactFlow>
        </div>

        <aside className="right-panel">
          <div className="panel-heading">
            <div className="panel-icon"><Bot size={17} /></div>
            <div><h2>Node settings</h2><p>Edit the selected step</p></div>
          </div>

          {selectedNode ? (
            <div className="editor-fields">
              <label>Node type</label>
              <div className="readonly-field">
                {selectedNode.type === "decision" ? "AI Decision" : "Outcome"}
              </div>

              <label>Node name</label>
              <input
                value={selectedData?.label || ""}
                onChange={(event) => updateSelected("label", event.target.value)}
                className="field"
              />

              {selectedNode.type === "decision" ? (
                <>
                  <label>AI decision prompt</label>
                  <textarea
                    className="field prompt-field"
                    value={selectedData?.prompt || ""}
                    onChange={(event) => updateSelected("prompt", event.target.value)}
                    placeholder="Ask a yes/no question..."
                  />
                  <div className="hint">The AI must respond with exactly YES or NO.</div>
                  <div className="branch-guide">
                    <span className="yes-port">● YES</span>
                    <span className="no-port">● NO</span>
                    <small>Connect each handle to a different node.</small>
                  </div>
                </>
              ) : (
                <>
                  <label>Outcome description</label>
                  <textarea
                    className="field prompt-field"
                    value={selectedData?.outcome || ""}
                    onChange={(event) => updateSelected("outcome", event.target.value)}
                  />
                </>
              )}
              <button
                className="delete-button"
                onClick={() => {
                  if (nodes.length <= 1) return;
                  setNodes((current) => current.filter((node) => node.id !== selectedId));
                  setEdges((current) => current.filter(
                    (edge) => edge.source !== selectedId && edge.target !== selectedId,
                  ));
                  setSelectedId("");
                }}
              >
                Delete selected node
              </button>
            </div>
          ) : (
            <p className="empty-hint">Select a node on the canvas to edit it.</p>
          )}

          <div className="panel-divider" />
          <label>Starting decision</label>
          <select
            className="field"
            value={startNodeId}
            onChange={(event) => setStartNodeId(event.target.value)}
          >
            {decisions.map((node) => (
              <option value={node.id} key={node.id}>
                {(node.data as DecisionData).label}
              </option>
            ))}
          </select>
          <div className="hint">Execution begins at this decision node.</div>
        </aside>
      </section>

      <section className="bottom-grid">
        <div className="bottom-panel">
          <div className="bottom-title"><GitBranch size={16} /> Execution logs</div>
          {execution?.logs?.length ? (
            <div className="log-list">
              {execution.logs.map((log: any, index: number) => (
                <div className="log-row" key={`${log.nodeId}-${index}`}>
                  <span className={log.answer === "NO" ? "log-no" : "log-yes"}>
                    {log.answer === "NO" ? <XCircle size={16} /> : <CheckCircle2 size={16} />}
                  </span>
                  <div><strong>{log.nodeLabel}</strong><small>{log.message}</small></div>
                  <time>{new Date(log.timestamp).toLocaleTimeString()}</time>
                </div>
              ))}
            </div>
          ) : <p className="empty-hint">Run the workflow to see each AI decision here.</p>}
        </div>

        <div className="bottom-panel status-panel">
          <div className="bottom-title"><Bot size={16} /> Execution status</div>
          <div className="status-value">
            <span className={`status-pill ${execution?.status || "idle"}`}>
              {execution?.status || "idle"}
            </span>
          </div>
          {execution?.result && <p className="result-text">{execution.result}</p>}
          {execution?.error && <p className="error-text">{execution.error}</p>}
          <p className="notice">{notice}</p>
          <a href="http://localhost:8288" target="_blank" rel="noreferrer" className="inngest-link">
            Open Inngest dashboard →
          </a>
        </div>
      </section>

      <footer className="footer">
        FLOWPILOT <span>·</span> BE-09 AI DECISION FLOW <span>·</span> POWERED BY REACT FLOW + INNGEST
      </footer>
    </main>
  );
}

export default function WorkflowEditor() {
  return (
    <ReactFlowProvider>
      <WorkflowCanvas />
    </ReactFlowProvider>
  );
}
