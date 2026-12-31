"""Custom SQLAlchemy types supporting PostgreSQL pgvector with SQLite JSON fallback."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, TypeDecorator

try:
    from pgvector.sqlalchemy import Vector as PGVector
except Exception:  # pragma: no cover
    PGVector = None


class EmbeddingVector(TypeDecorator[list[float]]):
    """Stores embeddings as pgvector Vector(dim) on PostgreSQL and JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 384) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql" and PGVector is not None:
            return dialect.type_descriptor(PGVector(self.dim))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: list[float] | None, dialect: Any) -> Any:
        if value is None:
            return None
        return [float(x) for x in value]

    def process_result_value(self, value: Any, dialect: Any) -> list[float] | None:
        if value is None:
            return None
        return [float(x) for x in value]
