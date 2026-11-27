"""Checks that the ShopEase dev setup works: database, sample data and Claude API.

Run with:  uv run check_setup.py
"""

import os
import sys

import anthropic
import psycopg
from dotenv import load_dotenv

load_dotenv()


def check_database() -> bool:
    url = os.environ.get("DATABASE_URL")
    if not url:
        print("FAIL  DATABASE_URL is missing from .env")
        return False
    try:
        with psycopg.connect(url, connect_timeout=5) as conn:
            customers = conn.execute("SELECT count(*) FROM customers").fetchone()[0]
            orders = conn.execute("SELECT count(*) FROM orders").fetchone()[0]
            planted = conn.execute(
                "SELECT count(*) FROM orders WHERE id IN (1042, 1043, 1050, 1061, 1077, 1099)"
            ).fetchone()[0]
    except Exception as exc:  # noqa: BLE001 - show any connection problem plainly
        print(f"FAIL  Database: {exc}")
        print("      Is Docker running? Try: docker compose up -d")
        return False
    print(f"OK    Database: {customers} customers, {orders} orders, {planted}/6 planted orders")
    return planted == 6


def check_claude() -> bool:
    # ANTHROPIC_BASE_URL (optional) points the SDK at Ollama instead of Anthropic.
    using_ollama = bool(os.environ.get("ANTHROPIC_BASE_URL"))
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key or (not using_ollama and not key.startswith("sk-ant-")):
        print("FAIL  ANTHROPIC_API_KEY is missing or not set in .env")
        return False
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
    try:
        client = anthropic.Anthropic()
        reply = client.messages.create(
            model=model,
            max_tokens=1024,  # room for thinking models (e.g. qwen3) to reason first
            messages=[{"role": "user", "content": "Reply with exactly: ShopEase setup OK"}],
        )
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL  Claude API ({model}): {exc}")
        return False
    # Some models return a "thinking" block before the answer; keep only text blocks.
    text = " ".join(b.text for b in reply.content if b.type == "text").strip()
    if not text:
        print(f"FAIL  Claude API ({model}): no text in reply (stop_reason={reply.stop_reason})")
        return False
    print(f"OK    Claude API ({model}): {text}")
    return True


if __name__ == "__main__":
    results = [check_database(), check_claude()]
    print("\nAll good. You're ready to build." if all(results) else "\nFix the FAIL lines above, then run again.")
    sys.exit(0 if all(results) else 1)
    