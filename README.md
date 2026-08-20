# 🐳 Hermes Token & Cost Tracker

> **From the creator of Orlo the Whale** 🐋 — remember mama said the sea is a cruel mistress, but local AI is a *paradise* compared to that cloud API bill in your inbox. This little script tells you exactly how much you'd be paying if you ran the same Hermes chats on the cheapest capable 2026 alternative (DeepSeek). Spoiler: you're saving a *lot*.

A zero-dependency Python script that reads **real** token counts straight from Hermes' `state.db` and tells you what those sessions would have cost on the cheapest capable alternative in 2026: **DeepSeek** (via OpenRouter pricing).

No guesswork on token counts. All counts come from Hermes' own logs — only the $/token rates are external assumptions.

---

## ✨ Features

- **Real token data**, not estimates — reads from `~/.hermes/state.db`
- Shows totals across **all sessions** (count, API calls, input/output tokens)
- Breaks down your **most recent session** with duration and per-model cost
- **Monthly projection mode** — plug in your daily hours and see a DeepSeek bill
- Zero third-party dependencies. Only Python 3 standard library (`sqlite3`, `argparse`, `time`, `os`)
- Zero network calls. Purely local read-only.
- **10/10 public-repo safety.** No secrets. No PII. No writes.

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- [Hermes desktop agent](https://github.com/OrloTheWhale/Orlo-the-whale-setup) installed and used at least once (so `~/.hermes/state.db` exists)

### Run it

```bash
# Default report: all sessions + your most recent session
python3 hermes_token_tracker.py

# Project monthly cost at 5 hours/day for 30 days
python3 hermes_token_tracker.py --project 5

# Project 6 hours/day across a 31-day month
python3 hermes_token_tracker.py --project 6 --days 31
```

---

## 🧾 Example Output

```
================================================================
 HERMES TOKEN & COST TRACKER  (real counts from state.db)
================================================================
 Total sessions logged : 47
 Total API calls       : 1,294
 Total input tokens    : 3,211,400
 Total output tokens   : 812,750
----------------------------------------------------------------
 COST IF RUN ON DEEPSEEK (OpenRouter, live rates):
   deepseek/deepseek-chat     $1.29
   deepseek/deepseek-r1       $4.28
----------------------------------------------------------------
 THIS SESSION: sess_abc123
   model         : hermes-local
   input tokens  : 84,320
   output tokens : 12,050
   api calls     : 38
   duration      : 42.7 min
   REAL cost (free model, as logged): $0.00
   If it had used DeepSeek instead:
     deepseek/deepseek-chat     $0.0264 (~2.64¢)
     deepseek/deepseek-r1       $0.0892 (~8.92¢)
----------------------------------------------------------------
 PROJECTION @ 5.0 hrs/day x 30 days
   (using this session's rate: 1,975 in-tok/min, 282 out-tok/min)
   equivalent sessions/day : 7.0
     deepseek/deepseek-chat     $5.53 / month
     deepseek/deepseek-r1       $18.68 / month
----------------------------------------------------------------
```

---

## 🧮 Pricing: Why DeepSeek?

> **All dollar figures in this script are COMPARISONS to DeepSeek — the cheapest currently available capable model as of 2026.**

Hermes (the desktop agent) can run against free/local models, so `state.db` contains **no cost data of its own**. To give you a meaningful number, the tracker shows you what *equivalent* token usage would cost at 2026's lowest mainstream API price point:

| Model | Input / 1M tokens | Output / 1M tokens | Source |
|-------|-------------------|--------------------|--------|
| `deepseek/deepseek-chat` | **$0.20** | **$0.80** | OpenRouter, verified 2026-07-20 |
| `deepseek/deepseek-r1`   | **$0.70** | **$2.50** | OpenRouter, verified 2026-07-20 |

### Context vs other 2026 providers (rough guide)

| Provider | $ range (in/out per 1M) |
|----------|--------------------------|
| **DeepSeek (used here)** | $0.20–0.70 / $0.80–2.50  ← the cheapest *capable* option |
| OpenRouter (misc small models) | $0.05–2.00 / $0.10–6.00 |
| OpenAI GPT-4o class | $2.50–5.00 / $10.00–20.00 |
| Anthropic Claude Sonnet/Opus class | $3.00–15.00 / $15.00–75.00 |

So if this tracker says `$4.28 / month` on deepseek-r1, your real bill on a flagship API could easily be **10–50× that**. DeepSeek is the *floor* — treat the numbers as a best-case scenario for API usage, not a ceiling.

See [OpenRouter pricing](https://openrouter.ai/models) for live updates.

---

## 🔧 Customization Guide

Everything worth changing lives in the top of the file in **2 spots**.

### 1. Add / edit model pricing

Open [hermes_token_tracker.py](hermes_token_tracker.py) and edit the `PRICING` dict (around **line 27**):

```python
PRICING = {
    "deepseek/deepseek-chat": {"in": 0.20 / 1_000_000, "out": 0.80 / 1_000_000},
    "deepseek/deepseek-r1":   {"in": 0.70 / 1_000_000, "out": 2.50 / 1_000_000},
    # 👇 EXAMPLES — copy-paste and edit
    "anthropic/claude-sonnet-4": {"in": 3.00 / 1_000_000, "out": 15.00 / 1_000_000},
    "openai/gpt-5":              {"in": 2.50 / 1_000_000, "out": 10.00 / 1_000_000},
    "local/free":                {"in": 0.0,            "out": 0.0},
}
```

**Rule:** keys are just labels — they don't need to match what's in the DB. Every key you add will show up as a new row in the cost report and monthly projection.

### 2. Change where Hermes' DB lives

Around **line 24**:

```python
# Default — works for standard Hermes installs
DB = os.path.expanduser("~/.hermes/state.db")

# Example: if you keep Hermes in a custom location
# DB = "/Volumes/External/hermes-profile/state.db"
```

### 3. Change the default projection window

Lines **45–47** in `main()`:

```python
ap.add_argument("--project", type=float, default=0, ...)  # hours/day
ap.add_argument("--days", type=int, default=30)           # days/period
```

Set `default=8` on `--project` to always do an 8-hr workday projection without passing the flag. Or `default=31` on `--days` for long-month defaults.

### 4. Add a `--db /path/to/state.db` flag (advanced)

If you want to inspect multiple `state.db` files (e.g. old backups), add an argparse arg:

```python
ap.add_argument("--db", default=os.path.expanduser("~/.hermes/state.db"),
                help="path to a hermes state.db file to inspect")
```

…then swap `conn = sqlite3.connect(DB)` → `conn = sqlite3.connect(args.db)`.

### 5. Change output formatting

- **USD format** → `fmt_usd()` function, **line 36**. Tweak to use your locale, add commas, drop the cents-for-subpenny hint, etc.
- **Report layout** → everything is plain `print()` calls. Hack to taste.
- **Per-session breakdown (future)** → the SQL already exposes `display_name` on **line 64**. Swap `LIMIT 1` → `LIMIT 10` and wrap lines 84–98 in a loop to get a top-10 sessions table.

---

## ❓ FAQ

### Does this send any data anywhere?

No. Zero network imports, zero network calls. It opens `state.db` read-only and prints to your terminal. That's it.

### Does it modify my Hermes state?

No. The script runs only `SELECT` statements against the DB and does **not** write to disk anywhere.

### The numbers say $X — does that match my actual credit card bill?

Only if you're literally using DeepSeek via OpenRouter for every call. Hermes runs local/free models by default, so your real bill is **$0** — the script is showing you *the opportunity cost* — what *comparable* API usage would cost on the cheapest capable 2026 alternative.

### How do I update the pricing?

Open the `PRICING` dict, check [OpenRouter models](https://openrouter.ai/models) for the latest rates, divide each per-million figure by `1_000_000` in the dict, and re-run. No network fetch, no config files — it's all inline.

### It crashes with `sqlite3.OperationalError: no such table: sessions`?

Means Hermes hasn't created `state.db` yet — open Hermes, have one chat, close it, then rerun.

---

## 📜 License

MIT — do what you want, attribution appreciated but not required.

*Made with 🐳 energy from the mind behind [Orlo the Whale](https://github.com/OrloTheWhale) — swim away my little fish!*
