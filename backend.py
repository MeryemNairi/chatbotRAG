"""Simple RAG backend for answering questions about a PDF with OpenAI."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import List, Sequence

import numpy as np
from openai import OpenAI
from pypdf import PdfReader


@dataclass
class DocumentChunk:
    text: str
    embedding: np.ndarray
    source: str


class RAGChatbot:
    """Minimal Retrieval Augmented Generation helper."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
        top_k: int = 3,
    ) -> None:
        self.client = OpenAI()
        self.model = model
        self.embedding_model = embedding_model
        self.top_k = top_k
        self._chunks: List[DocumentChunk] = []
        self._history: List[dict[str, str]] = []

    @property
    def has_index(self) -> bool:
        """Whether a document has been indexed."""
        return bool(self._chunks)

    @property
    def history(self) -> List[dict[str, str]]:
        """Copy of the conversation history."""
        return list(self._history)

    @property
    def chunk_count(self) -> int:
        """Number of document chunks currently indexed."""
        return len(self._chunks)

    def reset(self) -> None:
        """Clear stored chunks and conversation history."""
        self._chunks = []
        self._history = []

    def index_pdf(self, file_bytes: bytes, source: str) -> None:
        """Parse a PDF file, create embeddings, and store them for retrieval."""
        text = self._extract_text(file_bytes, source)
        if not text.strip():
            raise ValueError("No extractable text found in the PDF.")

        chunks = self._chunk_text(text)
        embeddings = self._embed_texts(chunks)

        self._chunks = []
        for chunk, embedding in zip(chunks, embeddings):
            self._chunks.append(
                DocumentChunk(text=chunk, embedding=embedding, source=source)
            )
        self._history = []

    def chat(self, question: str, temperature: float = 0.2) -> str:
        """Answer a question using retrieved PDF context and OpenAI chat completion."""
        if not self._chunks:
            raise RuntimeError("Please upload a PDF first.")

        retrieved = self._retrieve(question)
        context = "\n\n".join(chunk.text for chunk in retrieved)
        prompt = (
            "You are an assistant that answers questions about the provided PDF.\n"
            "Use only the supplied context. If the answer isn't in the context, say you don't know.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}"
        )

        messages = [{"role": "system", "content": "You are a helpful assistant."}]
        messages.extend(self._history)
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )

        answer = response.choices[0].message.content.strip()
        self._history.append({"role": "user", "content": question})
        self._history.append({"role": "assistant", "content": answer})
        return answer

    def _extract_text(self, file_bytes: bytes, source: str) -> str:
        reader = PdfReader(BytesIO(file_bytes))
        texts: List[str] = []
        for page_number, page in enumerate(reader.pages, start=1):
            content = page.extract_text() or ""
            header = f"[{source} - page {page_number}]"
            texts.append(f"{header}\n{content.strip()}")
        return "\n\n".join(texts)

    def _chunk_text(self, text: str, chunk_size: int = 500, chunk_overlap: int = 100) -> List[str]:
        words = text.split()
        if not words:
            return []

        chunks: List[str] = []
        step = max(chunk_size - chunk_overlap, 1)

        for start in range(0, len(words), step):
            chunk_words = words[start : start + chunk_size]
            if not chunk_words:
                continue
            chunks.append(" ".join(chunk_words))

        return chunks

    def _embed_texts(self, texts: Sequence[str]) -> List[np.ndarray]:
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=list(texts),
        )
        return [
            np.array(data.embedding, dtype=np.float32)
            for data in response.data
        ]

    def _retrieve(self, query: str) -> List[DocumentChunk]:
        query_embedding = self.client.embeddings.create(
            model=self.embedding_model,
            input=[query],
        ).data[0].embedding
        query_vector = np.array(query_embedding, dtype=np.float32)
        query_norm = np.linalg.norm(query_vector) or 1.0

        scored = []
        for chunk in self._chunks:
            chunk_norm = np.linalg.norm(chunk.embedding) or 1.0
            score = float(np.dot(query_vector, chunk.embedding) / (query_norm * chunk_norm))
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in scored[: self.top_k]]


__all__ = ["RAGChatbot"]


