# CLAUDE.md

Guidance for AI assistants working in this repository.

## What this is

A **Telegram bot for personal finance tracking**, written in Python. Users send
natural-language messages in Portuguese (e.g. *"gastei 50 no mercado"*) and the
bot parses them into expense/income transactions, stored in SQLite. It also
supports slash commands for reports, charts, budgets, and history.

The user-facing language is **Brazilian Portuguese** — commands, categories,
replies, and most identifiers in the code are in Portuguese. Keep new
user-facing strings and code naming consistent with this convention.

## Architecture

Four flat modules at the repo root, no package structure:

| File | Responsibility |
|------|----------------|
| `bot.py` | Entry point. Telegram handlers (commands + free-text), message formatting, `main()` polling loop. |
| `ai_agent.py` | Natural-language intent parsing. Decides gasto (expense) / receita (income) / consultar_saldo (balance) and extracts value, category, description. |
| `database.py` | SQLite access layer. All persistence functions. |
| `graficos.py` | Chart generation with matplotlib (returns PNG bytes). |

Data flow for a free-text message:
`bot.mensagem_livre` → `ai_agent.processar_mensagem` → returns
`{"tipo": "acao"|"texto", ...}` → `bot._executar_acao` calls `database.*` →
reply formatted and sent.

## Important: the "IA" is rule-based, not an LLM

The README describes the bot as using "IA (Claude)" / the Anthropic API, and
mentions setting an Anthropic API key. **This is not what the code does.**
`ai_agent.py` is pure regex + keyword matching — there is no `anthropic`
dependency, no API call, and `.env.example` contains only
`TELEGRAM_BOT_TOKEN`. Treat the README's AI claims as aspirational/outdated.

If asked to "improve the AI" or "integrate Claude", that would be a real
feature addition (add the `anthropic` package, an API key, and replace the
logic in `ai_agent.processar_mensagem`), not a bug fix. Confirm intent before
assuming the LLM path already exists.

## Parsing logic (`ai_agent.py`)

- `CATEGORIAS` — the canonical list of 10 expense categories.
- `KEYWORDS` — maps categories to trigger words for `_inferir_categoria`.
- Intent regexes: `_GASTO` (expense), `_RECEITA` (income), `_SALDO` (balance query).
- `_extrair_valor` pulls a monetary amount; `_extrair_descricao` strips the value
  and action words to leave a clean description.
- Fallback: a message with a value but no clear intent is **assumed to be an
  expense**. A message with no value returns a help text (`"tipo": "texto"`).
- `categorizar_texto` and `graficos.grafico_barras_mensal` /
  `database.listar_transacoes` exist but are **not currently wired into any
  handler** — helpers kept for reuse.

## Database (`database.py`)

- SQLite, single file. Path: `financas.db` under `RAILWAY_VOLUME_MOUNT_PATH`
  (defaults to `.` locally). On Railway this must be a mounted volume, or data
  is lost on redeploy.
- Two tables: `transacoes` (id, user_id, tipo, valor, categoria, descricao, data)
  and `orcamentos` (user_id, categoria, limite, mes — unique per triple).
- `tipo` is constrained to `'gasto'` or `'receita'`.
- Every user is isolated by Telegram `user_id`; all queries filter on it.
- Month strings are `YYYY-MM`; dates are `YYYY-MM-DD`. Filtering uses
  `strftime('%Y-%m', data)`.
- `init_db()` is idempotent (`CREATE TABLE IF NOT EXISTS`) and called at startup.
- Connections go through the `get_conn()` context manager, which auto-commits.

## Bot commands (`bot.py`)

`/start`, `/ajuda`, `/resumo [YYYY-MM]`, `/grafico [YYYY-MM]`, `/historico`,
`/orcamento [<categoria> <valor>]`, `/deletar <id>`. Any non-command text goes
to the free-text AI handler. Budget alerts (🟢/🟡/🔴 at 80% / 100%) are appended
automatically when an expense is registered.

## Running locally

```bash
pip install -r requirements.txt
cp .env.example .env          # set TELEGRAM_BOT_TOKEN
python bot.py
```

- Python 3.11 (see `runtime.txt`).
- Requires a Telegram bot token from @BotFather. Without `TELEGRAM_BOT_TOKEN`
  set, `main()` raises `ValueError` immediately.
- The bot uses **long polling** (`app.run_polling()`), not webhooks.

## Deployment

Configured for **Railway** (nixpacks builder):
- `railway.toml` — build/deploy config, `restartPolicyType = "always"`.
- `nixpacks.toml` — installs deps and runs `python bot.py`.
- `Procfile` — `worker: python bot.py` (runs as a worker, not a web service).
- Set `RAILWAY_VOLUME_MOUNT_PATH` to a persistent volume so `financas.db`
  survives restarts.

## Conventions & notes

- No test suite, linter config, or CI in the repo. Verify changes by running
  the bot against a real test token, or by exercising `database.py` /
  `ai_agent.py` functions directly in a Python REPL.
- No async in `database.py` / `ai_agent.py` — they are synchronous and called
  from async Telegram handlers. Keep them fast (SQLite is local, so fine).
- Telegram replies use `parse_mode="Markdown"`; be careful with special
  characters in dynamic strings.
- Currency is formatted as `R$ {valor:,.2f}` throughout.
- `.gitignore` excludes `.env` and `*.db` — never commit secrets or the database.

## Git workflow

- Develop on the designated feature branch; commit with clear messages and push
  with `git push -u origin <branch>`.
- Do not open a pull request unless explicitly asked.
