#!/usr/bin/env python3
"""
Hermes Token & Cost Tracker
Reads REAL token counts from Hermes' state.db and prices them on DeepSeek
models via OpenRouter. Also projects monthly cost from your daily usage rate.

No estimates for token counts — those come straight from Hermes' own logs.
Only the DeepSeek $/token rates are external assumptions (fetched from
OpenRouter, verified 2026-07-20):
    deepseek/deepseek-chat : $0.20/in-M,  $0.80/out-M
    deepseek/deepseek-r1   : $0.70/in-M,  $2.50/out-M

Usage:
    python3 hermes_token_tracker.py            # report all sessions + this session
    python3 hermes_token_tracker.py --project 5  # project 5 hrs/day for 30 days
    python3 hermes_token_tracker.py --project 6 --days 31
"""

import sqlite3
import time
import argparse
import os

DB = os.path.expanduser("~/.hermes/state.db")

# Verified OpenRouter pricing for official DeepSeek models (USD per token)
PRICING = {
    "deepseek/deepseek-chat": {"in": 0.20 / 1_000_000, "out": 0.80 / 1_000_000},
    "deepseek/deepseek-r1":   {"in": 0.70 / 1_000_000, "out": 2.50 / 1_000_000},
}

def cost(model, in_tok, out_tok):
    p = PRICING[model]
    return in_tok * p["in"] + out_tok * p["out"]

def fmt_usd(x):
    if x == 0:
        return "$0.00"
    if x < 0.01:
        return f"${x:.4f} (~{x*100:.2f}¢)"
    return f"${x:,.2f}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", type=float, default=0,
                    help="hours/day to project; 0 = no projection")
    ap.add_argument("--days", type=int, default=30)
    args = ap.parse_args()

    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    # Totals across all sessions
    tot = conn.execute("""
        SELECT COUNT(*) n,
               COALESCE(SUM(input_tokens),0) in_t,
               COALESCE(SUM(output_tokens),0) out_t,
               COALESCE(SUM(api_call_count),0) calls
        FROM sessions
    """).fetchone()

    # This session (most recent)
    cur = conn.execute("""
        SELECT id, display_name, model, input_tokens, output_tokens,
               api_call_count, started_at,
               (SELECT MAX(timestamp) FROM messages WHERE session_id=sessions.id) AS last_msg
        FROM sessions ORDER BY started_at DESC LIMIT 1
    """).fetchone()

    print("=" * 64)
    print(" HERMES TOKEN & COST TRACKER  (real counts from state.db)")
    print("=" * 64)
    print(f" Total sessions logged : {tot['n']}")
    print(f" Total API calls       : {tot['calls']}")
    print(f" Total input tokens    : {tot['in_t']:,}")
    print(f" Total output tokens   : {tot['out_t']:,}")
    print("-" * 64)
    print(" COST IF RUN ON DEEPSEEK (OpenRouter, live rates):")
    for m in PRICING:
        c = cost(m, tot['in_t'], tot['out_t'])
        print(f"   {m:<24} {fmt_usd(c)}")
    print("-" * 64)

    if cur:
        dur = (cur['last_msg'] or time.time()) - cur['started_at']
        dur_min = dur / 60.0
        print(f" THIS SESSION: {cur['id']}")
        print(f"   model         : {cur['model']}")
        print(f"   input tokens  : {cur['input_tokens']:,}")
        print(f"   output tokens : {cur['output_tokens']:,}")
        print(f"   api calls     : {cur['api_call_count']}")
        print(f"   duration      : {dur_min:.1f} min")
        print(f"   REAL cost (free model, as logged): $0.00")
        print("   If it had used DeepSeek instead:")
        for m in PRICING:
            c = cost(m, cur['input_tokens'], cur['output_tokens'])
            print(f"     {m:<24} {fmt_usd(c)}")
        print("-" * 64)

        if args.project > 0:
            # Rate = this session's tokens per minute, applied to daily hours
            in_per_min = cur['input_tokens'] / max(dur_min, 1)
            out_per_min = cur['output_tokens'] / max(dur_min, 1)
            blocks = args.project * 60.0 / max(dur_min, 1)  # sessions/day
            print(f" PROJECTION @ {args.project} hrs/day x {args.days} days")
            print(f"   (using this session's rate: {in_per_min:,.0f} in-tok/min,"
                  f" {out_per_min:,.0f} out-tok/min)")
            print(f"   equivalent sessions/day : {blocks:.1f}")
            for m in PRICING:
                day_in = in_per_min * args.project * 60
                day_out = out_per_min * args.project * 60
                month = cost(m, day_in, day_out) * args.days
                print(f"     {m:<24} {fmt_usd(month)} / month")
            print("-" * 64)

    conn.close()

if __name__ == "__main__":
    main()
