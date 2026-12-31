"""Optional downloader for large open-source ML weights (never committed to git).

SkillBridge AI runs completely offline/zero-key by default without executing this script.
Run this only if you explicitly enable heavier local models in `.env`:
- EMBEDDING_PROVIDER=sentence_transformers  -> intfloat/multilingual-e5-small
- STT_PROVIDER=faster_whisper               -> faster-whisper tiny
- LLM_PROVIDER=ollama                       -> prints ollama pull command
"""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Download optional SkillBridge AI ML models")
    parser.add_argument("--embeddings", action="store_true", help="Download intfloat/multilingual-e5-small (~470 MB)")
    parser.add_argument("--whisper", action="store_true", help="Download faster-whisper tiny (~75 MB)")
    parser.add_argument("--print-ollama", action="store_true", help="Print Ollama pull instructions")
    args = parser.parse_args()

    if not any([args.embeddings, args.whisper, args.print_ollama]):
        parser.print_help()
        print("\nNote: No weights are required for SkillBridge AI's default zero-key mode.")
        return

    if args.embeddings:
        from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

        print("Downloading intfloat/multilingual-e5-small into local HF cache...")
        SentenceTransformer("intfloat/multilingual-e5-small")

    if args.whisper:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]

        print("Downloading faster-whisper tiny (int8)...")
        WhisperModel("tiny", device="cpu", compute_type="int8")

    if args.print_ollama:
        print("Run: ollama pull qwen2.5:3b  (and set LLM_PROVIDER=ollama in .env)")


if __name__ == "__main__":
    main()
