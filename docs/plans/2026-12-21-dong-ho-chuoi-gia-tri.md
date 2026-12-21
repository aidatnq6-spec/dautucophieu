# Đồng hồ đầu tư → Chuỗi giá trị Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For each phase of Đồng hồ đầu tư, list the lesson's sectors with their years-beat count and every value chain of that sector with its current reading.

**Architecture:** A pure function `clock_chains(clock_out, chains)` in `market/clock_chains.py` joins `investment_clock.clock()` output with `scored_chains()` by ICB name. The clock route and the `dong_ho_dau_tu` MCP tool add its result as `chuoi_theo_pha`; the web clock section renders it with phase buttons.

**Tech Stack:** Python 3.11 (FastAPI, pytest), Next.js/React (vitest, Playwright).

**Spec:** docs/superpowers/specs/2026-12-21-dong-ho-chuoi-gia-tri-design.md

## Global Constraints

- No new source, no file written, no ticker named; chain/factor text in MCP masked with `name_hider(read_listing(root))`.
- Status keys as elsewhere: `tot`, `xau`, `trung_tinh`, `chua_danh_gia`; overall label only for approved chains (`LABELS`).
- Default phase: `hien_tai.pha`, else `hien_tai.nghieng` (marked `ro: false`), else none.

## Review Focus

- A sector of the lesson with no chain → `chuoi: []`, page says "chưa có chuỗi giá trị" (test in Task 1 and Task 3).
- A sector with no years counted (absent from clock `nganh`) → `hon`/`so_nam` null, page says "chưa có năm nào" (Task 1, Task 3).
- No current quarter (`hien_tai` None) → `pha_mac_dinh` None, page selects the first phase without the "hiện tại" tag (Task 1, Task 3).
- Unapproved / stale chain → `da_duyet: false`, `nhan: null` (Task 1).
- Event factors are not listed as good or bad (Task 1).

---

### Task 1: `clock_chains`

**Files:** Create `backend/src/investment_agent/market/clock_chains.py`; Test `backend/tests/market/test_clock_chains.py`

**Interfaces:**
- Produces: `clock_chains(clock_out: dict, chains: list[dict]) -> dict` returning
  `{"pha_mac_dinh": str|None, "ro": bool|None, "pha": {phase: [{"nganh", "hon": int|None, "so_nam": int|None, "chuoi": [{"ten", "da_duyet", "nhan", "ty_trong": {tot,xau,trung_tinh,chua_danh_gia}, "dang_tot": [label], "dang_xau": [label]}]}]}, "luu_y": str}`; phases in `PHASES` order, sectors in the lesson's order.

- [ ] Tests: default phase from `pha`, from `nghieng` (`ro` False), None; sector with/without chains; history numbers copied from the clock cell; unapproved chain has `nhan` None; event factors excluded from `dang_tot`/`dang_xau`.
- [ ] Run, see red; implement; run, see green; commit.

### Task 2: route and MCP

**Files:** Modify `api/routes/macro.py` (`clock_route`), `public_tools.py` (`dong_ho_dau_tu`), `mcp_server.py` docstring, `docs/claude-project-instructions.md`, plugin skill `dautu-vimo` if it lists the clock fields, `plugins/dautucophieu/.claude-plugin/plugin.json` version bump. Tests: `backend/tests/api/test_macro_route.py`, `backend/tests/test_public_tools.py`.

- [ ] Tests: route returns `chuoi_theo_pha` with `pha` keys of the four phases; MCP output masks a listed company name in `ten`.
- [ ] Red, implement, green, full backend suite, commit.

### Task 3: web

**Files:** Modify `apps/web/src/components/investment-clock.tsx`; Test `investment-clock.test.ts`; e2e `tests/e2e/macro.spec.ts`.

- [ ] Unit test for exported `chainText(c)` → "tốt 60% · xấu 20% · trung tính 0% · chưa đánh giá 20%" and for "chưa có chuỗi giá trị".
- [ ] Render block "Pha hiện tại → chuỗi giá trị" with buttons per phase, default per `pha_mac_dinh`; e2e checks the block appears.
- [ ] typecheck, lint, unit tests, e2e for macro spec; commit.
