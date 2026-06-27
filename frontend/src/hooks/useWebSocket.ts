import { useCallback, useEffect, useRef, useState } from "react";

export interface WSEvent {
  event: "started" | "agent_complete" | "done" | "error";
  agent?: string;
  status?: string;
  elapsed_ms?: number;
  result?: unknown;
  message?: string;
  theorem?: string;
}

export function useProofWS(onEvent: (e: WSEvent) => void) {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);

  const send = useCallback((payload: unknown) => {
    const ws = new WebSocket(`ws://${window.location.host}/ws/prove`);
    wsRef.current = ws;

    ws.onopen = () => { setConnected(true); ws.send(JSON.stringify(payload)); };
    ws.onmessage = (e) => {
      try { onEvent(JSON.parse(e.data) as WSEvent); }
      catch { /* ignore non-JSON */ }
    };
    ws.onclose = () => setConnected(false);
    ws.onerror = () => setConnected(false);
  }, [onEvent]);

  const close = useCallback(() => {
    wsRef.current?.close();
    setConnected(false);
  }, []);

  useEffect(() => () => wsRef.current?.close(), []);

  return { send, close, connected };
}
