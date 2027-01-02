# Hỏi đáp qua Telegram, bước 1: kế hoạch

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** the owner asks in a private Telegram chat and the app on this machine answers with the web assistant's figures.

**Architecture:** an always-on process long-polls `getUpdates`, parses by keywords, reads the signed internal API and replies. Pairing state is a small file shared with the API.

**Tech Stack:** Python 3.11, httpx, FastAPI, Next.js, PowerShell scheduled task.

**Spec:** docs/superpowers/specs/2027-01-02-hoi-dap-telegram-design.md

## Global Constraints
- Paired account only, private chat only; no AI; read-only; missing figures are said to be missing.
- No question, answer, account ID or token in logs, tests or Git.
- Pairing code: 6 digits, 10 minutes, one use, 5 wrong tries. Late: asked more than 2 minutes ago. Silent listener: 5 minutes.

## Review Focus
- The API is down: the answer says it cannot read, never "nothing to note" (Task 3).
- One update raises an error: the next ones are still answered (Task 4).
- A button from an account that is no longer paired, or pressed in a group, gives no figures (Task 4).
- A stranger guessing codes: silent without a pending code, and the code dies after 5 tries (Tasks 1, 4).
- A long brief is split under 4,096 characters (Task 4).

### Task 1: pairing — `services/telegram_pairing.py`, test `backend/tests/services/test_telegram_pairing.py`
Produces: `new_code(data_dir, *, now) -> str`; `try_code(data_dir, text, user_id, *, now) -> bool | None` (None: no pending code or not a code);
`owner_id(data_dir) -> int | None`; `status(data_dir, *, now) -> dict`; `unpair(data_dir)`; `beat(data_dir, *, now)`; `silent(data_dir, *, now) -> bool`.
- [x] Tests red: right code pairs once; expired, sixth try, plain text; hash only on disk; silent after 5 minutes only when paired. Then code, green, commit.

### Task 2: keywords — `services/assistant_words.py`, shared `apps/web/src/lib/assistant-cases.json`
Produces: `parse(text, symbols) -> Intent(kind, symbol=None, focus=None)`.
- [x] Cases file run by vitest and pytest. Red in Python, then code, green, commit.

### Task 3: answers — `services/assistant_answers.py`; `signed_headers(..., body=b"")` in `api/warmup.py`
Produces: `answer(intent, read) -> Answer(title, lines, buttons)`; `read(path, body=None) -> dict | None` (None: not read); `buttons: list[list[tuple[label, data]]]`.
- [x] Tests red for each of the six questions, each stock focus and every `None`; code, green, commit.

### Task 4: listener — `telegram_chat.py` (module run by the task)
Produces: `Bot(token, client)` with `updates(offset)`, `send(chat_id, text, buttons)`, `ack(callback_id)`; `handle(update, *, bot, read, data_dir, now)`; `run(...)`.
- [x] Tests red for the Review Focus lines, late answers, `/menu`, pairing by message; code, green, commit.

### Task 5: Cài đặt and health — `/internal/notifications/chat` (GET, POST, DELETE), `components/telegram-chat.tsx`, `services/system_health.py`
- [x] Route tests, health test, e2e test, `search-index`; code, green, commit.

### Task 6: Windows — `run-telegram-chat.ps1`, `restart-telegram-chat.ps1`, `register-tasks.ps1`, `update-app.ps1`, docs
- [x] Script tests red, code, green; CLAUDE.md, docs/operations/windows.md; verify, merge, register the task.
