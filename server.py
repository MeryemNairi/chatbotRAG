"""FastAPI server exposing the RAG chatbot endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from backend import RAGChatbot


class ChatRequest(BaseModel):
    question: str
    temperature: Optional[float] = 0.2


class ChatResponse(BaseModel):
    answer: str
    history: List[dict[str, str]]


load_dotenv()

app = FastAPI(title="Portfolio Chatbot API", version="1.0.0")
chatbot = RAGChatbot()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/upload", response_model=dict)
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    data = await file.read()
    try:
        chatbot.index_pdf(data, file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to index PDF: {exc}") from exc

    return {"message": f"Indexed {file.filename}", "chunks": chatbot.chunk_count}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if not chatbot.has_index:
        raise HTTPException(status_code=400, detail="Upload a PDF before chatting.")

    try:
        answer = chatbot.chat(request.question, temperature=request.temperature or 0.2)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {exc}") from exc

    return ChatResponse(answer=answer, history=chatbot.history)


@app.post("/reset", response_model=dict)
async def reset() -> dict:
    chatbot.reset()
    return {"message": "Conversation reset."}


@app.get("/health", response_model=dict)
async def health() -> dict:
    return {"status": "ok", "has_index": chatbot.has_index}

