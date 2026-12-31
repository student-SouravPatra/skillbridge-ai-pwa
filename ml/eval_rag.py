"""ML Evaluation: Multilingual RAG gold-set retrieval (Recall@3, MRR, Latency)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

GOLD_QUERIES = [
    {"lang": "en", "query": "Do I enter UPI PIN to receive cashback refund?", "expected_slug": "safe-upi-scams-upi-pin-golden-rule"},
    {"lang": "hi", "query": "पैसे लेने के लिए यूपीआई पिन डालना चाहिए क्या?", "expected_slug": "safe-upi-scams-upi-pin-golden-rule"},
    {"lang": "en", "query": "How do I spot fake KYC or electricity bill scam calls?", "expected_slug": "safe-upi-scams-spot-kyc-otp-scams"},
    {"lang": "ta", "query": "போலி UPI மோசடி பணம்", "expected_slug": "safe-upi-scams-upi-pin-golden-rule"},
    {"lang": "en", "query": "Save prepaid mobile data pack settings wifi", "expected_slug": "smartphone-basics-wifi-and-data-saver"},
    {"lang": "en", "query": "Never install unknown APK files from WhatsApp", "expected_slug": "smartphone-basics-safe-app-installs"},
    {"lang": "en", "query": "Write a polite WhatsApp payment reminder for customer", "expected_slug": "ai-customer-replies-polite-payment-reminder"},
    {"lang": "hi", "query": "दुकान का रोज़ का नकद और UPI हिसाब कैसे रखें", "expected_slug": "smart-bookkeeping-daily-cash-upi-log"},
    {"lang": "en", "query": "Take clear product photos with cheap phone window daylight", "expected_slug": "trade-content-marketing-clean-product-photos"},
    {"lang": "en", "query": "RTCF framework role task context format prompt", "expected_slug": "prompt-engineering-rtcf-prompt-framework"},
    {"lang": "en", "query": "Use SUMIFS formula spreadsheet sales condition", "expected_slug": "data-spreadsheets-core-formulas"},
    {"lang": "en", "query": "Prepare interview answers using STAR method", "expected_slug": "web-coding-freelance-mock-interview-star"},
]


async def evaluate() -> dict:
    with tempfile.TemporaryDirectory(prefix="sb_rag_eval_") as tmp:
        db_path = Path(tmp) / "eval.db"
        os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path.as_posix()}"
        os.environ["DATABASE_SYNC_URL"] = f"sqlite:///{db_path.as_posix()}"
        os.environ["APP_ENV"] = "test"

        from app.ai.rag import retrieve_relevant_chunks
        from app.core.config import get_settings
        from app.db.seed import seed_database
        from app.db.session import get_engine, get_session_factory, reset_engine

        get_settings.cache_clear()
        reset_engine()
        await seed_database()

        factory = get_session_factory()
        hits_at_3 = 0
        mrr_sum = 0.0
        latencies_ms: list[float] = []
        details = []

        async with factory() as db:
            for item in GOLD_QUERIES:
                t0 = time.perf_counter()
                chunks = await retrieve_relevant_chunks(db, item["query"], language_code=item["lang"], top_k=5)
                dt = (time.perf_counter() - t0) * 1000.0
                latencies_ms.append(dt)

                slugs = [c.lesson_slug for c in chunks]
                rank = next((i + 1 for i, s in enumerate(slugs) if s == item["expected_slug"]), None)
                if rank and rank <= 3:
                    hits_at_3 += 1
                if rank:
                    mrr_sum += 1.0 / rank
                details.append({
                    "lang": item["lang"],
                    "query": item["query"],
                    "expected": item["expected_slug"],
                    "rank": rank,
                    "top_hit": slugs[0] if slugs else None,
                    "top_score": chunks[0].score if chunks else 0.0,
                })

        recall_3 = round(hits_at_3 / len(GOLD_QUERIES), 3)
        mrr = round(mrr_sum / len(GOLD_QUERIES), 3)
        avg_ms = round(sum(latencies_ms) / len(latencies_ms), 2)
        await get_engine().dispose()
        return {
            "status": "PASS" if recall_3 >= 0.70 else "WARN",
            "embedding_provider": "local_multilingual_hash",
            "gold_queries": len(GOLD_QUERIES),
            "recall_at_3": recall_3,
            "mrr": mrr,
            "avg_latency_ms": avg_ms,
            "details": details,
        }


def main() -> None:
    report = asyncio.run(evaluate())
    out = ROOT / "ml" / "artifacts" / "rag_eval.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "details"}, indent=2))


if __name__ == "__main__":
    main()
