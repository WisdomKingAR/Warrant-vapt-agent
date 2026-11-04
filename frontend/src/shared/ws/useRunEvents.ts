"use client";

import { useEffect, useRef, useState } from "react";

// ---------------------------------------------------------------------------
// RunEvent union — mirrors backend WS message types
// ---------------------------------------------------------------------------
interface BaseEvent {
  type: string;
  runId?: string;
}

export interface ConnectedEvent extends BaseEvent { type: "connected" }
export interface PongEvent extends BaseEvent { type: "pong" }
export interface RunStartedEvent extends BaseEvent { type: "runStarted"; mode: string }
export interface PlanProposedEvent extends BaseEvent { type: "planProposed"; planId: string; steps: unknown[] }
export interface GateDecisionEvent extends BaseEvent { type: "gateDecision"; decision: "ALLOW" | "DENY" | "HOLD"; reason?: string }
export interface ApprovalRequestedEvent extends BaseEvent { type: "approvalRequested"; approvalId: string; action: string }
export interface ApprovalDecidedEvent extends BaseEvent { type: "approvalDecided"; approvalId: string; decision: "ALLOW" | "DENY" }
export interface ActionStartedEvent extends BaseEvent { type: "actionStarted"; actionId: string; tool: string }
export interface ActionFinishedEvent extends BaseEvent { type: "actionFinished"; actionId: string; result: unknown }
export interface ActionFailedEvent extends BaseEvent { type: "actionFailed"; actionId: string; error: string }
export interface FindingCreatedEvent extends BaseEvent { type: "findingCreated"; findingId: string; severity: string; title: string }
export interface FindingRejectedEvent extends BaseEvent { type: "findingRejected"; findingId: string; reason?: string }
export interface LlmCallEvent extends BaseEvent { type: "llmCall"; prompt: string; response: string }
export interface RunStoppedEvent extends BaseEvent { type: "runStopped"; reason?: string }
export interface ReportReadyEvent extends BaseEvent { type: "reportReady"; reportId: string }

export type RunEvent =
  | ConnectedEvent
  | PongEvent
  | RunStartedEvent
  | PlanProposedEvent
  | GateDecisionEvent
  | ApprovalRequestedEvent
  | ApprovalDecidedEvent
  | ActionStartedEvent
  | ActionFinishedEvent
  | ActionFailedEvent
  | FindingCreatedEvent
  | FindingRejectedEvent
  | LlmCallEvent
  | RunStoppedEvent
  | ReportReadyEvent;

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------
const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
const RECONNECT_DELAY_MS = 2000;

export function useRunEvents(runId: string | null): {
  events: RunEvent[];
  connected: boolean;
  error: string | null;
} {
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    if (!runId) {
      setEvents([]);
      setConnected(false);
      setError(null);
      return;
    }

    let destroyed = false;

    function connect() {
      if (destroyed) return;
      const ws = new WebSocket(`${WS_BASE}/ws/runs/${runId}`);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!mountedRef.current) return;
        setConnected(true);
        setError(null);
      };

      ws.onmessage = (ev: MessageEvent) => {
        if (!mountedRef.current) return;
        try {
          const data = JSON.parse(ev.data as string) as RunEvent;
          setEvents((prev) => [...prev, data]);
        } catch {
          // ignore malformed frames
        }
      };

      ws.onerror = () => {
        if (!mountedRef.current) return;
        setError("WebSocket error");
      };

      ws.onclose = () => {
        if (!mountedRef.current) return;
        setConnected(false);
        if (!destroyed) {
          reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY_MS);
        }
      };
    }

    connect();

    return () => {
      destroyed = true;
      if (reconnectTimer.current !== null) {
        clearTimeout(reconnectTimer.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [runId]);

  return { events, connected, error };
}
