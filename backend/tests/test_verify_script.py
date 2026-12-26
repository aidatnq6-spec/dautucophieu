"""verify.ps1 builds the web app into its own folder, so the running app's .next is never replaced under it (26/11/2026).

That evening the build step rebuilt apps/web/.next under the running `next start`: pages hung on "Đang tải…" or failed to load.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps" / "web"


def verify_lines():
    text = (ROOT / "scripts" / "windows" / "verify.ps1").read_text(encoding="utf-8-sig")
    return [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]


def test_the_build_step_writes_to_its_own_folder_cleared_first_and_restores_next_env():
    ls = verify_lines()
    build = next(l for l in ls if l.startswith("'web build'"))
    assert "NEXT_DIST_DIR" in build and ".next-verify" in build
    clear = next(i for i, l in enumerate(ls) if "Remove-Item" in l and ".next-verify" in l)
    assert clear < next(i for i, l in enumerate(ls) if l.startswith("'web typecheck'"))  # stale types never reach tsc
    # put back after every check (the build and the browser tests' dev server both rewrite it), even when one fails
    restore = next(i for i, l in enumerate(ls) if "checkout" in l and "next-env.d.ts" in l)
    assert ls[restore - 1] == "} finally {" and restore > next(i for i, l in enumerate(ls) if l.startswith("'browser e2e 3/3'"))


def test_next_reads_the_folder_and_the_verify_build_is_known_to_typescript_and_git():
    config = (WEB / "next.config.ts").read_text(encoding="utf-8")
    assert re.search(r"distDir:\s*process\.env\.NEXT_DIST_DIR\s*\|\|\s*\"\.next\"", config)
    include = json.loads((WEB / "tsconfig.json").read_text(encoding="utf-8"))["include"]
    # else the build rewrites tsconfig.json itself to add them
    assert {".next-verify/types/**/*.ts", ".next-verify/dev/types/**/*.ts"} <= set(include)
    assert ".next-verify/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_the_checks_run_side_by_side_and_the_browser_tests_in_three_parts_after_them_owner_25_12_2026():
    """Every backend test is in exactly one part: the named folders, and all the rest with those folders left out, so a new folder is run."""
    text = (ROOT / "scripts" / "windows" / "verify.ps1").read_text(encoding="utf-8-sig")
    parts = re.search(r"\$parts = \[ordered\]@\{(.*?)\n\}", text, re.S)[1]
    named = re.findall(r"'([a-z]+)'", re.sub(r"(?m)^\s*'[^']+'\s*=", "", parts))
    assert named and len(named) == len(set(named)) and all((ROOT / "backend" / "tests" / n).is_dir() for n in named)
    rest = next(l for l in text.splitlines() if "'backend pytest (còn lại)'" in l)
    assert "--ignore" in text and "$parts.Values" in text and rest
    lanes = re.search(r"\$lanes = @\((.*?)\n\)", text, re.S)[1]
    assert re.search(r"'web typecheck', 'web build'", lanes)  # the build writes types the typecheck reads: one after the other
    assert "browser e2e" not in lanes  # slows under load
    listed = set(re.findall(r"'([^']+)'", lanes))
    checks = set(re.findall(r"(?m)^    '([^']+)'\s*=", re.search(r"\$checks = \[ordered\]@\{(.*?)\n\}", text, re.S)[1]))
    assert checks - listed == {f"browser e2e {i}/3" for i in (1, 2, 3)}  # no check is defined and never run
    assert '"browser e2e $_/3"' in text and all(f"$env:E2E_LANE = '{i}/3'" in text for i in (1, 2, 3))


def test_each_part_of_the_browser_tests_has_its_own_ports_and_folders_owner_25_12_2026():
    """Parts sharing a port, a build folder, a results folder or a store would break each other."""
    script = (ROOT / "scripts" / "windows" / "test-e2e.ps1").read_text(encoding="utf-8-sig")
    assert "(3100 + $lane), (8765 + $lane)" in script and '".next-e2e-$lane"' in script
    code = "\n".join(l for l in script.splitlines() if not l.startswith("#"))
    # another program on this computer holding the API port (owner, 26/12/2026): the next free one ten up, never that program stopped
    assert "$apiPort += 10" in code and code.index("$apiPort += 10") < code.index("$env:PYTHON_API_ORIGIN")
    assert "3100\\s" not in code and "'3100'" not in code and ":8765" not in code
    assert "test-results/lane-" in (WEB / "playwright.config.ts").read_text(encoding="utf-8")
    assert "process.env.APP_ORIGIN" in (ROOT / "tests" / "e2e" / "helpers.ts").read_text(encoding="utf-8")
    include = set(json.loads((WEB / "tsconfig.json").read_text(encoding="utf-8"))["include"])
    for i in (1, 2, 3):  # else `next dev` rewrites tsconfig.json to add them
        assert {f".next-e2e-{i}/types/**/*.ts", f".next-e2e-{i}/dev/types/**/*.ts"} <= include
    assert ".next-e2e-*/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
