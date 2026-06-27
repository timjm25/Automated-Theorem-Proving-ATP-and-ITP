"""WebSocket endpoint for real-time proof progress streaming."""
from __future__ import annotations
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from atlas.agents.orchestrator import Orchestrator

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/prove")
async def ws_prove(websocket: WebSocket):
    """
    Client sends: {"theorem": "...", "language": "auto", ...}
    Server streams: {"event": "agent_complete", "agent": "...", "result": {...}}
    Server sends: {"event": "done", "result": {...}} at completion
    """
    await websocket.accept()

    try:
        data = await asyncio.wait_for(websocket.receive_json(), timeout=10.0)
    except (asyncio.TimeoutError, Exception):
        await websocket.close(code=1003)
        return

    theorem = data.get("theorem", "")
    if not theorem:
        await websocket.send_json({"event": "error", "message": "No theorem provided"})
        await websocket.close()
        return

    await websocket.send_json({"event": "started", "theorem": theorem[:200]})

    async def on_progress(agent_type: str, result: dict) -> None:
        try:
            await websocket.send_json({
                "event": "agent_complete",
                "agent": agent_type,
                "status": result.get("status"),
                "elapsed_ms": result.get("elapsed_ms"),
            })
        except Exception:
            pass

    try:
        orchestrator = Orchestrator()
        final = await orchestrator.run(
            theorem=theorem,
            language=data.get("language", "auto"),
            strategy=data.get("strategy", "auto"),
            timeout=min(int(data.get("timeout", 60)), 300),
            on_progress=on_progress,
        )
        await websocket.send_json({"event": "done", "result": final})
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await websocket.send_json({"event": "error", "message": str(exc)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
