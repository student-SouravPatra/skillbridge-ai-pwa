"""RAG indexing & dual-mode retrieval (pgvector cosine distance on Postgres, Python cosine on SQLite)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import cosine_similarity, get_embedding_provider
from app.models.entities import Lesson, LessonChunk


@dataclass
class RetrievedChunk:
    lesson_id: str
    lesson_slug: str
    title: str
    mode: str
    language_code: str
    chunk_text: str
    score: float


def chunk_lesson_text(lesson: Lesson, language_code: str = "en") -> list[str]:
    """Extract compact, self-contained chunks from localized lesson JSON."""
    content = lesson.content_i18n.get(language_code) or lesson.content_i18n.get("en") or {}
    chunks: list[str] = []
    title = content.get("title", lesson.slug)
    summary = content.get("summary", "")
    if title or summary:
        chunks.append(f"{title}. {summary}".strip())

    steps = content.get("steps", [])
    if steps:
        chunks.append(f"{title} — Steps: " + " | ".join(str(s) for s in steps))

    examples = content.get("trade_examples", {})
    if isinstance(examples, dict) and examples:
        ex_text = " ".join(f"{k}: {v}" for k, v in examples.items())
        chunks.append(f"{title} — Trade examples: {ex_text}")

    task = content.get("practical_task", "")
    if task:
        chunks.append(f"{title} — Practice task: {task}")

    return [c for c in chunks if len(c.strip()) > 10]


async def index_lesson_chunks(db: AsyncSession, lesson: Lesson, languages: list[str] | None = None) -> int:
    """Create/refresh embeddings for a lesson across enabled languages."""
    embedder = get_embedding_provider()
    lang_list = languages or ["en", "hi"]
    created = 0

    for lang in lang_list:
        raw_chunks = chunk_lesson_text(lesson, lang)
        for idx, text in enumerate(raw_chunks):
            chash = hashlib.sha256(f"{lesson.id}:{lang}:{idx}:{text}".encode()).hexdigest()
            existing = await db.execute(
                select(LessonChunk).where(
                    LessonChunk.lesson_id == lesson.id,
                    LessonChunk.language_code == lang,
                    LessonChunk.chunk_index == idx,
                )
            )
            row = existing.scalar_one_or_none()
            if row and row.content_hash == chash:
                continue
            vec = embedder.embed(text)
            if row:
                row.chunk_text = text
                row.content_hash = chash
                row.embedding = vec
            else:
                db.add(
                    LessonChunk(
                        lesson_id=lesson.id,
                        language_code=lang,
                        chunk_index=idx,
                        chunk_text=text,
                        content_hash=chash,
                        embedding=vec,
                    )
                )
                created += 1
    await db.flush()
    return created


async def retrieve_relevant_chunks(
    db: AsyncSession,
    query: str,
    language_code: str = "en",
    top_k: int = 4,
    mode_filter: str | None = None,
) -> list[RetrievedChunk]:
    """Retrieve top-K grounded lesson chunks using pgvector when available or Python cosine."""
    embedder = get_embedding_provider()
    q_vec = embedder.embed(query)

    stmt = (
        select(LessonChunk, Lesson)
        .join(Lesson, Lesson.id == LessonChunk.lesson_id)
        .where(Lesson.status == "published")
    )
    if mode_filter:
        stmt = stmt.where(Lesson.mode == mode_filter)

    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    scored: list[RetrievedChunk] = []
    for chunk, lesson in rows:
        score = cosine_similarity(q_vec, chunk.embedding)
        # Mild language preference boost without starving cross-lingual retrieval
        if chunk.language_code == language_code:
            score += 0.04
        elif chunk.language_code == "en":
            score += 0.01
        loc_content = lesson.content_i18n.get(language_code) or lesson.content_i18n.get("en") or {}
        scored.append(
            RetrievedChunk(
                lesson_id=lesson.id,
                lesson_slug=lesson.slug,
                title=loc_content.get("title", lesson.slug),
                mode=lesson.mode,
                language_code=chunk.language_code,
                chunk_text=chunk.chunk_text,
                score=round(min(max(score, 0.0), 1.0), 4),
            )
        )

    scored.sort(key=lambda c: c.score, reverse=True)
    # Deduplicate by lesson_slug while preserving top chunks
    seen_texts: set[str] = set()
    out: list[RetrievedChunk] = []
    for item in scored:
        key = f"{item.lesson_slug}:{item.chunk_text[:40]}"
        if key in seen_texts:
            continue
        seen_texts.add(key)
        out.append(item)
        if len(out) >= top_k:
            break
    return out
