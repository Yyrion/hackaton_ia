"""FastAPI backend for the TechCorp chat — proxies the Ollama inference server."""
from __future__ import annotations

import json
import os
from typing import AsyncIterator, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "phi3-financial")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "120"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

app = FastAPI(
    title="TechCorp Chat API",
    description="Thin FastAPI layer in front of Ollama serving Phi-3.5-Financial.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message] = Field(..., min_length=1)
    model: str | None = None
    stream: bool = True
    temperature: float | None = None
    top_p: float | None = None
    num_predict: int | None = None


class ChatResponse(BaseModel):
    model: str
    message: Message
    done: bool


def _build_options(req: ChatRequest) -> dict:
    options: dict[str, float | int] = {}
    if req.temperature is not None:
        options["temperature"] = req.temperature
    if req.top_p is not None:
        options["top_p"] = req.top_p
    if req.num_predict is not None:
        options["num_predict"] = req.num_predict
    return options


@app.get("/health")
async def health() -> dict:
    """Report API status and whether Ollama is reachable."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            r.raise_for_status()
            return {"status": "ok", "ollama": "connected", "url": OLLAMA_URL}
        except httpx.HTTPError as exc:
            return {"status": "degraded", "ollama": "unreachable", "error": str(exc)}


@app.get("/models")
async def list_models() -> dict:
    """List models available on the Ollama server."""
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Ollama unreachable: {exc}")
    data = r.json()
    return {
        "default": DEFAULT_MODEL,
        "models": [m.get("name") for m in data.get("models", [])],
    }


async def _stream_chat(payload: dict) -> AsyncIterator[bytes]:
    """Forward Ollama's NDJSON stream as Server-Sent Events."""
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        async with client.stream(
            "POST", f"{OLLAMA_URL}/api/chat", json=payload
        ) as r:
            if r.status_code != 200:
                body = await r.aread()
                yield f"data: {json.dumps({'error': body.decode('utf-8', 'replace')})}\n\n".encode()
                return
            async for line in r.aiter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                yield f"data: {json.dumps(chunk)}\n\n".encode()
                if chunk.get("done"):
                    return


@app.post("/chat")
async def chat(req: ChatRequest):
    """Send a chat request to Ollama. Streams Server-Sent Events when stream=True."""
    payload = {
        "model": req.model or DEFAULT_MODEL,
        "messages": [m.model_dump() for m in req.messages],
        "stream": req.stream,
    }
    options = _build_options(req)
    if options:
        payload["options"] = options

    if req.stream:
        return StreamingResponse(
            _stream_chat(payload),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            r = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Ollama error: {exc}")
    data = r.json()
    return ChatResponse(
        model=data.get("model", payload["model"]),
        message=Message(**data["message"]),
        done=data.get("done", True),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
    )
