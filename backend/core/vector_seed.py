r"""Seed sample documents into ChromaDB vector database.

Run:
    cd backend
    .venv\Scripts\python.exe core/vector_seed.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.vector_db import add_document, list_collections, query

SIGNALS = [
    {
        "doc_id": "sig_btc_001",
        "text": "BTCUSDT BUY signal — strong uptrend, volume breakout above resistance, RSI 68, entry 67400, TP 70200, SL 65800",
        "metadata": {"user_id": "usr_1", "symbol": "BTCUSDT", "type": "signal", "direction": "BUY", "timeframe": "1h"},
    },
    {
        "doc_id": "sig_eth_002",
        "text": "ETHUSDT SELL signal — bearish divergence near resistance, RSI 72, volume drying up, entry 3450, TP 3300, SL 3520",
        "metadata": {"user_id": "usr_2", "symbol": "ETHUSDT", "type": "signal", "direction": "SELL", "timeframe": "15m"},
    },
    {
        "doc_id": "sig_sol_003",
        "text": "SOLUSDT BUY signal — bullish engulfing candle on support, RSI 45, entry 142.50, TP 155, SL 138",
        "metadata": {"user_id": "usr_1", "symbol": "SOLUSDT", "type": "signal", "direction": "BUY", "timeframe": "4h"},
    },
]

PATTERNS = [
    {
        "doc_id": "pat_hs_001",
        "text": "Head and Shoulders reversal pattern — 15m timeframe, left shoulder 68200, head 69500, right shoulder 67800, neckline 67000",
        "metadata": {"user_id": "usr_1", "symbol": "BTCUSDT", "type": "pattern", "pattern": "head_and_shoulders"},
    },
    {
        "doc_id": "pat_double_bottom_002",
        "text": "Double Bottom pattern — 1h timeframe, first bottom 3350, second bottom 3380, neckline resistance 3520, breakout target 3650",
        "metadata": {"user_id": "usr_2", "symbol": "ETHUSDT", "type": "pattern", "pattern": "double_bottom"},
    },
]

AI_CONTEXT = [
    {
        "doc_id": "ai_riskeval_001",
        "text": "Risk evaluation framework: never risk more than 2% of equity per trade, use 1:2 risk-reward ratio, place stop loss below recent swing low, avoid trading during high-impact news events",
        "metadata": {"user_id": "usr_1", "type": "ai_context", "category": "risk_management"},
    },
    {
        "doc_id": "ai_tradingrules_002",
        "text": "Trading rules: trade only with trend, wait for confirmation candle, scale into positions gradually, take partial profits at TP1, move stop loss to breakeven after 1:1",
        "metadata": {"user_id": "usr_1", "type": "ai_context", "category": "trading_rules"},
    },
]


def main():
    print("=" * 60)
    print("Seeding ChromaDB vector database...")
    print("=" * 60)

    all_docs = SIGNALS + PATTERNS + AI_CONTEXT
    collections = {}

    for doc in all_docs:
        collection_name = doc["metadata"]["type"]
        add_document(
            collection_name=collection_name,
            doc_id=doc["doc_id"],
            text=doc["text"],
            metadata=doc["metadata"],
        )
        collections[collection_name] = collections.get(collection_name, 0) + 1

    print("\nSeeded documents per collection:")
    for col, count in collections.items():
        print(f"  {col}: {count} documents")

    print("\nCollections:", list_collections())

    # Test semantic query
    print("\n--- Test semantic query: 'BTC buy signal breakout' ---")
    res = query("signals", "BTC buy signal breakout", n_results=3)
    docs = res.get("documents", [[]])[0] if res.get("documents") else []
    for i, d in enumerate(docs, 1):
        print(f"  {i}. {d[:100]}...")

    print("\n" + "=" * 60)
    print("Seed complete. Vector DB ready for semantic search.")
    print("=" * 60)


if __name__ == "__main__":
    main()
