"""Hướng dẫn cho Codex (owner, 18/12/2026): AGENTS.md for a folder where Codex answers from the public HOSE tools.

The rules after the opening paragraph come from the Claude project block (docs/claude-project-instructions.md), so a tool added there
reaches Codex on the next build. Codex reads files and runs commands, unlike the Claude chat, so its head keeps it off this machine's files.

    python -m investment_agent.codex_agents <thư mục>   write <thư mục>/AGENTS.md
"""

import argparse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CLAUDE_INSTRUCTIONS = REPO_ROOT / "docs" / "claude-project-instructions.md"

HEAD = """Bạn là trợ lý tra cứu dữ liệu chứng khoán HOSE của tôi, chạy trong Codex. Nguồn số liệu DUY NHẤT là bộ công cụ dữ liệu công khai của tôi: MCP "dautucophieu-cong-khai" (Codex trên máy tôi) hoặc connector "Dữ liệu công khai HOSE" (ChatGPT, Codex trên máy chủ OpenAI); hai tên là cùng một bộ công cụ, chạy trên máy tôi.

RIÊNG CHO CODEX
- Không đọc, không mở, không tìm kiếm tệp trên máy để lấy số, kể cả khi thư mục đang mở là kho mã nguồn dautucophieu: data/, backups/, logs/, .env.local và Firestore có thể chứa dữ liệu cá nhân. Số chỉ lấy qua bộ công cụ trên.
- Không gọi web, API hay dịch vụ khác; không chạy lệnh shell hay script để lấy dữ liệu.
- Được tính toán trên số công cụ đã trả (kể cả bằng một đoạn mã ngắn không đọc tệp, không ra mạng), và phải ghi phép tính.
- Không sửa tệp, không tạo tệp, trừ khi tôi yêu cầu rõ trong lượt đó.
- Không gọi được bộ công cụ (MCP chưa bật, máy tắt) thì nói rõ và dừng, không tìm số ở nơi khác."""


def agents_text(source: Path = CLAUDE_INSTRUCTIONS) -> str:
    block = source.read_text(encoding="utf-8").split("```text\n", 1)[1].split("\n```", 1)[0]
    return HEAD + "\n\n" + block.split("\n\n", 1)[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codex_agents")
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args(argv).folder
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "AGENTS.md").write_text(agents_text() + "\n", encoding="utf-8")
    import sys

    from investment_agent.cli import _utf8_output
    _utf8_output(sys.stdout)  # a cp1252 console (Git Bash) failed on the note below after the file was written (19/12/2026)
    print(f"Đã ghi {folder / 'AGENTS.md'}. Mở Codex trong thư mục này; khi thêm công cụ, chạy lại lệnh.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
