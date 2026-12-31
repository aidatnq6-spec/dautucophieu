"""Plugin dautucophieu: manifest, local marketplace, bundled MCP server, and slash commands that name only the server's tools."""

import json
import re
from pathlib import Path

import anyio

from investment_agent.mcp_server import build_server

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "plugins" / "dautucophieu"


def server_tools(tmp_path) -> set[str]:
    async def run():
        return {t.name for t in await build_server(tmp_path).list_tools()}
    return anyio.run(run)


def test_marketplace_lists_the_plugin_from_this_repo():
    market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    assert market["name"] == "dautucophieu"
    assert [(p["name"], p["source"]) for p in market["plugins"]] == [("dautucophieu", "./plugins/dautucophieu")]


def test_manifest_names_no_email_and_bundles_the_public_data_server():
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "dautucophieu" and "email" not in json.dumps(manifest)
    servers = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    assert list(servers) == ["dautucophieu-cong-khai"]
    assert servers["dautucophieu-cong-khai"]["args"] == ["-m", "investment_agent.mcp_server"]
    assert "env" not in servers["dautucophieu-cong-khai"]  # no secret ever reaches the server
    assert not (REPO / ".mcp.json").exists()  # the plugin is the only registration, so the tools are not listed twice


def test_each_command_names_only_tools_the_server_has(tmp_path):
    tools = server_tools(tmp_path)
    skills = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
    assert [s.parent.name for s in skills] == ["dautu-ma", "dautu-quy", "dautu-sosanh", "dautu-thitruong", "dautu-vimo"]
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        assert text.startswith("---\n") and f"name: {skill.parent.name}\n" in text
        named = set(re.findall(r"`([a-z_]+)`", text))
        assert named and named <= tools | {"thieu"}, (skill.parent.name, named - tools)


def test_frontmatter_text_values_are_quoted_so_yaml_reads_them_as_strings():
    # An unquoted value holding ": " fails to parse and the skill loads with no name or description; one opening with "[" reads as a list.
    for skill in sorted((PLUGIN / "skills").glob("*/SKILL.md")):
        head = skill.read_text(encoding="utf-8").split("---\n")[1]
        fields = dict(line.split(": ", 1) for line in head.strip().splitlines())
        assert set(fields) == {"name", "description", "argument-hint"}, skill.parent.name
        for key in ("description", "argument-hint"):
            value = fields[key]
            assert value.startswith('"') and value.endswith('"') and '"' not in value[1:-1].replace('\\"', ""), (skill.parent.name, key)


def test_chat_project_instructions_name_every_server_tool_and_nothing_else(tmp_path):
    # docs/claude-project-instructions.md is pasted into the Claude Desktop Chat project; a new tool must be added there too.
    text = (REPO / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    block = text.split("```text\n", 1)[1].split("\n```", 1)[0]
    tools = server_tools(tmp_path)
    named = set(re.findall(r"\b([a-z]+(?:_[a-z]+)+)\b", block)) - {"khong_giao_dich", "du_kien", "lay_luc", "cau_truc_von", "leverage_rising", "net_debt_ebitda_high", "co_tuc", "dividends_over_profit", "borrowed_dividends", "ghi_chu_nam_tai_chinh", "nam_tai_chinh", "cach_tinh", "fetched_at", "as_of", "ly_do", "tep_cap_nhat_luc", "so_ky", "npat_parent", "minority_equity", "pham_vi", "su_kien_co_phieu", "mat_do", "dieu_chinh", "dividends_paid", "canh_bao_loi_nhuan_ngoai_ban_hang", "vuot_nguong", "ten_chi_so", "luu_y", "phien_thieu", "canh_bao_eps", "thieu_so_luong", "van_ban", "lich_kiem", "lech_gia", "tu_van_ban", "da_ngung", "thay_bang", "mau_dau_dong_tien", "quy_uoc_chuan", "nhom_chi_so", "sinh_loi", "lai_gop_mong", "chuoi_tang_truong", "khong_ve_co_phieu", "eps_thieu", "lnst_hon_eps", "chu_ky_tien", "supplier_stretch", "inventory_piling", "chi_so_ung_dung", "dong_von", "nguong_tren", "thanh_khoan", "hien_hanh", "bang_tien", "tuc_thoi", "liquidity_falling"}
    named |= {t for t in tools if re.search(rf"\b{t}\b", block)}  # single-word tools such as omo
    assert named == tools, named ^ tools
    assert "dautucophieu-cong-khai" in block and "thieu" in block


def test_dautu_ma_presents_the_sector_and_its_own_history_not_only_fetches_them():
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    fetch, show = text.split("## Trình bày", 1)[0], text.split("## Trình bày", 1)[1].split("## Quy tắc", 1)[0]
    steps = [int(n) for n in re.findall(r"^(\d+)\. ", fetch.split("## Lấy dữ liệu", 1)[1], re.M)]
    assert steps == list(range(1, len(steps) + 1))  # fetch steps numbered in order
    for tool in ("so_sanh_nganh", "dinh_gia_lich_su"):
        assert f"`{tool}`" in show, tool
    assert "ngay_cuoi" in show and "thang_thap_hon_hien_tai" in show


def test_dautu_ma_fetches_and_presents_report_quality_owner_12_12_2026():
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    fetch, show = text.split("## Trình bày", 1)[0], text.split("## Trình bày", 1)[1].split("## Quy tắc", 1)[0]
    assert "`chat_luong_bao_cao`" in fetch and "Chất lượng báo cáo" in show and "M-Score" in show and "không kết luận gian lận" in show


def test_buoi_4_signs_are_told_to_claude_owner_14_12_2026():
    """Behind the Numbers buổi 4 (13–14/12/2026): Năm gột rửa, Hộp bánh dự phòng, Lãi đầu tư không về tiền, Lãi vay ghi nhận mà không trả,
    Lãi đánh giá lại (công ty chứng khoán), Số dư đẹp đúng ngày chốt năm named in the tool, the skill and the Project instructions, plugin
    raised so the update takes it."""
    from investment_agent import mcp_server
    tool = Path(mcp_server.__file__).read_text(encoding="utf-8").split("def chat_luong_bao_cao", 1)[1].split('"""', 2)[1]
    skill = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    project = (Path(__file__).parents[2] / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    for name in ("gột rửa", "hộp bánh dự phòng", "lãi đầu tư không về tiền", "lãi vay ghi nhận mà không trả", "lãi đánh giá lại", "lỗ nằm ở AFS",
                 "số dư đẹp đúng ngày chốt năm"):
        for where, text in (("tool", tool), ("skill", skill), ("project", project)):
            assert name.lower() in text.lower(), (name, where)
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 36, 0)


def test_capitalised_interest_is_told_to_claude_owner_14_12_2026():
    """Lãi vay vốn hoá lớn (14/12/2026, after /dautu-ma KDH) named in the tool, the skill and the Project instructions, plugin raised."""
    from investment_agent import mcp_server
    tool = Path(mcp_server.__file__).read_text(encoding="utf-8").split("def chat_luong_bao_cao", 1)[1].split('"""', 2)[1]
    skill = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    project = (Path(__file__).parents[2] / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    for where, text in (("tool", tool), ("skill", skill), ("project", project)):
        assert "lãi vay vốn hoá lớn" in text.lower(), where
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 37, 0)


def test_other_income_is_told_to_claude_owner_14_12_2026():
    """Thu nhập khác bất thường lớn (14/12/2026, after /dautu-ma KDH) named in the tool, the skill and the Project instructions."""
    from investment_agent import mcp_server
    tool = Path(mcp_server.__file__).read_text(encoding="utf-8").split("def chat_luong_bao_cao", 1)[1].split('"""', 2)[1]
    skill = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    project = (Path(__file__).parents[2] / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    for where, text in (("tool", tool), ("skill", skill), ("project", project)):
        assert "thu nhập khác bất thường lớn" in text.lower(), where
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 38, 0)


def test_debt_due_is_told_to_claude_owner_14_12_2026():
    """Nợ vay đến hạn trong 12 tháng lớn (14/12/2026, after reading KDH's loan note) named in the tool, the skill and the Project instructions."""
    from investment_agent import mcp_server
    tool = Path(mcp_server.__file__).read_text(encoding="utf-8").split("def chat_luong_bao_cao", 1)[1].split('"""', 2)[1]
    skill = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    project = (Path(__file__).parents[2] / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    for where, text in (("tool", tool), ("skill", skill), ("project", project)):
        assert "nợ vay đến hạn trong 12 tháng lớn" in text.lower(), where
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 39, 0)


def test_loan_repayment_start_is_read_by_claude_owner_14_12_2026():
    """Long-term loans whose principal starts within 12 months, read from the loan note (14/12/2026: only 2 of 55 tickers' quarterly reports
    give it, so it is a reading instruction, not a sign), in the skill and the Project instructions."""
    skill = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    project = (Path(__file__).parents[2] / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    for where, text in (("skill", skill), ("project", project)):
        assert "bắt đầu trả gốc trong 12 tháng" in text and "vay dài hạn đến hạn trả" in text, where
        assert "không tính số tiền đến hạn" in text, where
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 40, 0)


def test_dautu_sosanh_sets_the_outside_funding_sign_side_by_side_owner_22_12_2026():
    text = (PLUGIN / "skills" / "dautu-sosanh" / "SKILL.md").read_text(encoding="utf-8")
    fetch, show = text.split("## Trình bày", 1)
    assert "`chat_luong_bao_cao`" in fetch
    assert "outside_funding" in show and "Sống nhờ tài trợ bên ngoài" in show and "mau_dau_dong_tien" in show


def test_dautu_ma_shows_the_five_ratio_groups_in_one_table_in_the_lesson_s_order_owner_23_12_2026():
    """Bảng 5 nhóm chỉ số (owner, 23/12/2026): liquidity, activity, debt and leverage, profitability, dividends and market in one table,
    the lesson's order, each group from its own field of bao_cao_tai_chinh; the separate tables are gone."""
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    show = text.split("## Trình bày", 1)[1].split("## Quy tắc", 1)[0]
    block = show.split("**Bảng 5 nhóm chỉ số**", 1)[1].split("\n   **", 1)[0]
    groups = ["Khả năng thanh toán", "Hoạt động", "Nợ và đòn bẩy", "Sinh lợi", "Cổ tức và thị trường"]
    assert [block.index(g) for g in groups] == sorted(block.index(g) for g in groups)
    fields = ["thanh_khoan", "chu_ky_tien", "cau_truc_von", "sinh_loi", "co_tuc"]
    assert [block.index(f) for f in fields] == sorted(block.index(f) for f in fields)
    for old in ("**Bộ chỉ số sinh lợi**", "**Khả năng thanh toán**", "**Cấu trúc vốn**", "**Cổ tức tiền**", "**Chu kỳ tiền**"):
        assert old not in show, old
    for flag in ("liquidity_falling", "supplier_stretch", "inventory_piling", "leverage_rising", "net_debt_ebitda_high", "dividends_over_profit"):
        assert flag in block, flag
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 96, 0)


def test_the_ticker_skill_reads_the_fiscal_year_note_word_for_word():
    """Ghi chú năm tài chính (owner, 23/12/2026): a company whose own year ends elsewhere than 31/12."""
    skill = (REPO / "plugins" / "dautucophieu" / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    assert "ghi_chu_nam_tai_chinh" in skill and "năm dương lịch" in skill
    version = json.loads((REPO / "plugins" / "dautucophieu" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(map(int, version.split("."))) >= (0, 98, 0)


def test_dautu_ma_reads_who_ebit_goes_to_and_the_interest_stress_owner_25_12_2026():
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    block = text.split("**Bảng 5 nhóm chỉ số**", 1)[1].split("\n   **", 1)[0]
    assert "chia_ebit" in block and "suc_chiu_dung_tra_lai" in block and "không phải dự báo" in block
    project = (REPO / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    assert "EBIT chia cho ai" in project and "Sức chịu đựng trả lãi" in project
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 101, 0)


def test_dautu_ma_reads_five_years_of_interest_cover_when_the_long_weak_sign_is_on_owner_25_12_2026():
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    block = text.split("**Bảng 5 nhóm chỉ số**", 1)[1].split("\n   **", 1)[0]
    assert "interest_cover_weak" in block and "đang hồi phục" in block and "chưa rõ chiều" in block
    assert "Khả năng trả lãi yếu kéo dài" in (REPO / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 102, 0)


def test_dautu_ma_says_why_net_debt_changed_owner_25_12_2026():
    text = (PLUGIN / "skills" / "dautu-ma" / "SKILL.md").read_text(encoding="utf-8")
    block = text.split("**Bảng 5 nhóm chỉ số**", 1)[1].split("\n   **", 1)[0]
    assert "no_rong_doi" in block and "con_lai" in block and "debt_funded_capex" in block
    assert "Vì sao nợ vay ròng đổi" in (REPO / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert tuple(int(x) for x in version.split(".")) >= (0, 103, 0)
