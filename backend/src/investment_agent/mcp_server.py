"""MCP dữ liệu công khai: `python -m investment_agent.mcp_server` serves public market data to Claude over stdio, read-only.

Only investment_agent.public_tools is wired in; no personal record is reachable from here (a test checks the imports).
"""

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from investment_agent.public_tools import PublicData, default_data_dir, vn_times

INSTRUCTIONS = (
    "Dữ liệu thị trường công khai của sàn HOSE từ kho trên máy (VNDirect, HOSE, nguồn vĩ mô công khai). Số giữ nguyên như trong kho, "
    "kèm nguồn và thời điểm lấy. Khi công cụ trả thieu=true thì nói rõ là thiếu và lý do, không ước lượng hay nội suy. "
    "Không có danh mục, giao dịch hay định giá cá nhân ở đây."
)
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)


def build_server(data_dir: Path | str | None = None) -> MCPServer:
    data = PublicData(data_dir or default_data_dir())
    server = MCPServer(name="dautucophieu-cong-khai", title="Dữ liệu công khai HOSE", instructions=INSTRUCTIONS)

    def tool(fn):
        return server.tool(annotations=READ_ONLY)(fn)

    @tool
    def thong_tin_ma(ma: str) -> dict:
        """Mã có niêm yết HOSE không, ngành ICB và thuộc VN30/VN100 không."""
        return vn_times(data.thong_tin_ma(ma))

    @tool
    def gia_ngay(ma: str, tu_ngay: str | None = None, den_ngay: str | None = None, so_phien: int = 60) -> dict:
        """Giá ngày (mở, cao, thấp, đóng, khối lượng) của một mã hoặc VNINDEX; ngày dạng YYYY-MM-DD; tối đa 500 phiên mới nhất."""
        return vn_times(data.gia_ngay(ma, tu_ngay, den_ngay, so_phien))

    @tool
    def lich_su_gia(ma: str, tu_ngay: str | None = None, den_ngay: str | None = None, mat_do: str = "thang") -> dict:
        """Giá đóng cửa dài hạn từ 2013 của một mã, nghìn đồng: giá ĐÃ điều chỉnh của VNDirect khi kho có (dieu_chinh=true; mat_do "thang"
        lấy phiên cuối mỗi tháng, "ngay" từng phiên, tối đa 800); nếu không, giá chưa điều chỉnh (dieu_chinh=false). Kèm các đợt thưởng,
        cổ tức cổ phiếu, phát hành thêm trong khoảng."""
        return vn_times(data.lich_su_gia(ma, tu_ngay, den_ngay, mat_do))

    @tool
    def dinh_gia_chi_so(chi_so: str = "VNINDEX", ty_le: str = "pe", so_diem: int = 60) -> dict:
        """P/E hoặc P/B theo ngày của VNINDEX hoặc VN30 (nguồn VNDirect); tep_cap_nhat_luc là giờ ứng dụng ghi tệp (UTC)."""
        return vn_times(data.dinh_gia_chi_so(chi_so, ty_le, so_diem))

    @tool
    def bao_cao_tai_chinh(ma: str, ky: str = "quy", so_ky: int = 8) -> dict:
        """Các dòng BCTC (kết quả kinh doanh, cân đối kế toán, lưu chuyển tiền tệ) theo kỳ quy hoặc nam, đơn vị đồng, các kỳ mới nhất;
        ten_dong là tên VNDirect của từng dòng, pham_vi nói dòng nào gồm cổ đông không kiểm soát; mau_dau_dong_tien là mẫu dấu CFO · CFI · CFF kèm ý nghĩa của từng kỳ đủ ba dòng; ky nam của doanh nghiệp thường có dupont từng năm
        (biên ròng, vòng quay tổng tài sản, đòn bẩy trên số bình quân, ROA, ROE = ROA × đòn bẩy, phần ROE do đòn bẩy thêm, nhân tố đổi nhiều nhất) và sinh_loi từng năm (biên gộp, biên LNTT, biên ròng trên doanh thu thuần, đệm lãi gộp =
        chi phí bán hàng + quản lý ÷ lợi nhuận gộp, lai_gop_mong khi từ 80%); chuoi_tang_truong từng năm (tăng trưởng doanh thu, LNST công ty mẹ,
        EPS cùng cơ sở cổ phiếu đọc từ báo cáo kết quả kinh doanh đã kiểm toán, lnst_hon_eps, khong_ve_co_phieu khi EPS chậm hơn LNST từ
        10 điểm %, eps_thieu lý do thiếu, câu đọc doc); thanh_khoan từng năm (hệ số thanh toán hiện hành, nhanh, bằng tiền, tức thời cuối năm), cau_truc_von từng năm (D/E = nợ chịu lãi ÷ tổng vốn chủ, nợ vay ròng ÷ vốn chủ, âm là tiền nhiều hơn nợ vay; vay dài hạn ÷ vốn chủ và ÷ tổng tài sản; nợ vay ròng ÷ EBITDA; EBIT ÷ lãi vay), co_tuc từng năm (cổ tức tiền đã trả trên lưu chuyển tiền tệ, tỷ lệ trả = cổ tức đã trả ÷ LNST công ty mẹ, tỷ lệ giữ lại = 1 − tỷ lệ trả; cổ tức trả trong năm thường là của năm trước; không gồm cổ tức bằng cổ phiếu), chia_ebit từng năm (lãi vay, thuế, cổ tức tiền, giữ lại ÷ EBIT, cộng lại 100%; ba_nam cộng năm đó và hai năm trước), no_rong_doi từng năm (vì sao nợ vay ròng đổi, đồng: doi = kinh_doanh + capex + co_tuc + phat_hanh + con_lai, dương là làm tăng nợ, con_lai là phần các dòng tiền này không giải thích; ba_nam cộng 3 năm), suc_chiu_dung_tra_lai (4 quý gần nhất: EBIT được giảm bao nhiêu thì khả năng trả lãi còn 4 lần và 1 lần, bảng giả định EBIT giảm × lãi suất tăng; không phải dự báo; thiếu thì ly_do), chu_ky_tien từng năm (vòng quay hàng tồn kho, phải thu, phải trả lần/năm; số ngày tồn kho, thu tiền khách hàng,
        trả người bán, chu kỳ chuyển đổi tiền mặt = tồn kho + thu tiền − trả người bán; số dư bình quân, 365 ngày). Kỳ nam có
        ghi_chu_nam_tai_chinh khi năm tài chính của mã không kết thúc 31/12: năm ở đây là năm dương lịch (tổng 4 quý), khác BCTC kiểm toán năm.
        Kỳ nam_tai_chinh (chỉ mã có năm tài chính kết thúc cuối quý khác 31/12): năm tài chính của công ty dựng từ 4 quý, tên theo tháng kết thúc
        (NTC 06/2025), kèm ket_thuc, cach_tinh và các bảng chỉ số như kỳ nam; không có EPS."""
        return vn_times(data.bao_cao_tai_chinh(ma, ky, so_ky))

    @tool
    def can_doi_ke_toan(ma: str, so_nam: int = 5) -> dict:
        """Bảng cân đối rút gọn theo năm: tài sản ngắn hạn (vốn lưu động: tiền, đầu tư ngắn hạn, phải thu, tồn kho), tài sản dài hạn (công suất:
        TSCĐ, XDCB dở dang, BĐS đầu tư, đầu tư dài hạn, lợi thế thương mại), nợ ngắn hạn (vay, phải trả người bán, người mua trả trước), nợ dài
        hạn, vốn chủ (vốn góp, thặng dư, LNST chưa phân phối, cổ đông không kiểm soát); mỗi dòng có tỷ trọng trên tổng tài sản và thay đổi so
        với cuối năm trước; năm tổng tài sản lệch tổng nguồn vốn ghi số lệch. nguon_su_dung: tài sản tăng thêm trong năm được tài trợ bằng gì (vay,
        chiếm dụng nhà cung cấp và khách hàng, lợi nhuận giữ lại, góp vốn) và tiền đi đâu (vốn lưu động hay công suất). Không có cho bảo
        hiểm; ngân hàng có mẫu riêng (cho vay khách hàng, chứng khoán, tiền gửi khách hàng, vốn liên ngân hàng, giấy tờ có giá), công ty chứng
        khoán cũng vậy (FVTPL, HTM, AFS, cho vay ký quỹ, vay ngắn hạn, LNST đã và chưa thực hiện). cho_vay_thuyet_minh (công ty phi tài chính):
        khoản công ty đem cho vay từ 2026, đọc từ thuyết minh BCTC từng kỳ, đầu năm và cuối kỳ, kèm trang; thiếu thì nói lý do."""
        return vn_times(data.can_doi_ke_toan(ma, so_nam))

    @tool
    def chi_so_tai_chinh(ma: str, so_ky: int = 8) -> dict:
        """Chỉ số tài chính theo quý do VNDirect tính: bộ ngành cho ngân hàng, chứng khoán, bảo hiểm; với doanh nghiệp thường là ROAE, ROIC,
        các biên lợi nhuận, nợ vay/vốn chủ, khả năng trả lãi, số ngày phải thu, tồn kho, phải trả… kèm ten_chi_so là tên VNDirect; doanh nghiệp thường có nhom_chi_so xếp các mã chỉ số theo 5 nhóm của bài phân tích BCTC (thanh toán,
        hoạt động, nợ và đòn bẩy, sinh lợi, cổ tức và thị trường) cùng dòng tiền và tăng trưởng, và chi_so_ung_dung là thanh toán nhanh, thanh toán bằng tiền
        ((tiền + tương đương tiền) ÷ nợ ngắn hạn), thanh toán tức thời ((tiền + đầu tư tài chính ngắn hạn) ÷ nợ ngắn hạn) ứng dụng tự tính từ báo cáo tài chính theo từng quý."""
        return vn_times(data.chi_so_tai_chinh(ma, so_ky))

    @tool
    def eps_co_tuc(ma: str, so_ky: int = 8) -> dict:
        """EPS, LNST công ty mẹ, vốn chủ (gồm thiểu số) theo năm và quý; lợi ích thiểu số cùng kỳ; cổ tức, phát hành, số cổ phiếu lưu hành."""
        return vn_times(data.eps_co_tuc(ma, so_ky))

    @tool
    def dinh_gia_ma(ma: str) -> dict:
        """Vốn hoá, P/E, P/B và số cổ phiếu do VNDirect công bố cho một mã, kèm ngày, quý lợi nhuận, giá ứng với số đó và độ lệch so với giá mới nhất.
        chi_phi_von (CGBA bài 3.2): Ke = Rf (TPCP 10 năm) + beta VNDirect × ERP Damodaran cho Việt Nam (không phải số chủ sở hữu tự đặt); wacc
        (doanh nghiệp thường) = tỷ trọng nợ vay sổ sách quý mới nhất × Kd × (1 − 20%) + tỷ trọng vốn chủ × Ke, Kd là lãi vay 4 quý ÷ nợ vay bình
        quân nhưng không thấp hơn Rf (kd_la_rf khi phải lấy Rf; vay_moi khi khoản vay mới trong năm chưa có lãi vay nên Kd lấy Rf), kèm beta_khong_no; roic_wacc: ROIC 4 quý VNDirect so với WACC cùng quý,
        huy_gia_tri khi ROIC dưới WACC; beta_khung (CGBA buổi 6): beta tự tính từ lợi suất ngày (Cov/Var) 100, 250, 500 phiên so với VN-Index và 250 phiên so với VN30, mỗi khung kèm r2 (phần biến động do thị trường, rủi ro hệ thống) và rieng = 1 − R² (rủi ro riêng của công ty), khung thiếu phiên ghi ly_do; BETA VNDirect tương ứng khung 250 phiên so với VN-Index; beta < 1 là phòng thủ, > 1 là tấn công; beta_khung.beta_am và canh_bao: các khung có beta âm có ý nghĩa thống kê (t ≤ −2, mỗi khung kèm t), cần kiểm tra dữ liệu trước khi dùng; gan_0 và ghi_chu: beta âm nhưng |t| < 2, đọc là xấp xỉ 0 (mã gần như không đi theo thị trường), không phải lỗi dữ liệu; thanh_khoan: khớp bình quân 20 phiên, kem_tin_cay khi dưới 100.000 cp/phiên (Ke vẫn dùng beta VNDirect), khi đó ke_dlom = Ke + dlom (1 điểm %, chiết khấu thiếu thanh khoản) chỉ để tham khảo; sml (CGBA buổi 6): riêng mã được hỏi, lợi suất 250 phiên trên giá đã điều chỉnh so với kỳ vọng CAPM Rf + β × (Rm − Rf) với β 250 phiên, Rm là lợi suất VN-Index cùng 250 phiên (tu_ngay, den_ngay), Rf là TPCP 10 năm (tỷ lệ, kèm ngày); ma.alpha là lợi suất trừ kỳ vọng, tren_duong khi dương, loai phong_thu (β < 1) hay tan_cong (β > 1); là quá khứ, không phải dự báo; kd_tong_hop (CGBA buổi 6 phần 2, doanh nghiệp thường): EBIT 4 quý (LNTT + lãi vay) ÷ lãi vay 4 quý tra hạng trong bảng Synthetic Rating của Damodaran (doanh nghiệp phi tài chính lớn, ngay_bang), Kd = Rf + default spread quốc gia Damodaran + spread của hạng, đặt cạnh kd_thuc_te (chenh_lech = thực tế − tổng hợp); chỉ để so, không thay Kd trong WACC; cau_truc_toi_uu (CGBA buổi 6 phần 2, doanh nghiệp thường): mô hình chi phí vốn của Damodaran, giữ nợ vay + vốn hóa, tỷ lệ nợ 0–90% (duong: beta tái đòn bẩy, Ke, hạng, Kd, WACC từng mức), Kd neo theo Kd thực tế (moc_kd), ty_le_no_toi_uu là mức WACC thấp nhất, nhanh trai (còn dư địa vay), phai (nợ nhiều hơn tối ưu) hay gan_toi_uu, chenh_wacc và phang (chênh dưới 0,1 điểm: không đủ kết luận), do_nhay ở giá ±20%; bien khi mức tối ưu là 90% (mức cuối mô hình thử), giai_thich_bien nói đó là giới hạn của mô hình, không phải dư địa vay thật; là mô hình, không phải khuyến nghị; dcf_fcfe (CGBA buổi 6 phần 2, doanh nghiệp thường): DCF ngược theo FCFE = lưu chuyển tiền HĐKD − capex + vay ròng, bình quân 3 năm (theo_nam), chiết khấu bằng Ke, vốn chủ thị trường = vốn hóa + cổ đông không kiểm soát, tang_truong_ngam_dinh và do_nhay Ke ± 1 điểm × tăng trưởng ± 1 điểm (lan_von_hoa); FCFE dao động mạnh theo vay ròng; dcf (CGBA bài 4.1): DCF ngược, tang_truong_ngam_dinh là mức FCFF (bình quân 3 năm) phải tăng đều mãi mãi để
        EV theo vốn hóa VNDirect bằng giá trị DCF với WACC trên (Gordon), do_nhay là giá trị vốn chủ DCF chia vốn hóa ở WACC ±1 điểm × tăng trưởng
        5% ±1 điểm; năm lỗ trước thuế (nam_lo) tính FCFF với thuế suất 0%, năm báo cáo năm thiếu dòng mà đủ 4 quý (nam_cong_quy) lấy tổng 4 quý; chỉ để tham khảo, không phải giá hợp lý. boi_so_tham_chieu: cung_nganh là trung vị P/E, P/B VNDirect của mọi mã HOSE cùng
        nhóm So sánh ngành (chỉ số dương, bỏ outlier theo rào Tukey 1,5 IQR, bo_outlier đếm số mã bị bỏ), lech_nganh đặt P/E, P/B VNDirect của chính mã cạnh rào
        Tukey của nhóm (cao hoặc thấp bất thường khi nằm ngoài rào, cần ít nhất 4 mã cùng nhóm có số dương; P/B trên rào mà P/E trong khoảng và ROE ngầm định
        P/B ÷ P/E cao hơn trung vị nhóm thì muc nói P/B cao vì ROE cao, kèm roe_ngam_dinh và roe_trung_vi_nhom; P/E trên rào mà LNST công ty mẹ 4 quý dưới một nửa bình quân 3 năm thì muc nói P/E cao vì lợi nhuận giảm (kèm tỷ lệ đó); q3_q1 là độ phân tán của nhóm, phan_tan_rong khi trên 3 lần thì không xếp mức vì so sánh
        kém tin cậy); ev_ebitda_lich_su là trung vị EV/EBITDA
        của chính mã trong 20 quý trước quý mới nhất (cần ít nhất 12) cạnh EV/EBITDA hiện tại, kèm EBITDA 4 quý và nợ ròng (tỷ đồng).
        Tỷ lệ là số thập phân; thiếu thì reason hoặc ly_do nói vì sao."""
        return vn_times(data.dinh_gia_ma(ma))

    @tool
    def so_sanh_nganh(ma: str, so_quy: int = 4) -> dict:
        """Đặt một mã cạnh các doanh nghiệp cùng ngành trên HOSE ở quý mới nhất (nhóm ICB cấp 4 khi có ít nhất 5 mã khác có số, không thì
        cấp 3, không thì cấp 2; cap_nganh nói cấp nào): 25 chỉ số (ROAE, ROIC, biên, vòng quay tổng tài sản 4 quý (ứng dụng tính), nợ vay,
        khả năng trả lãi, thanh toán, dòng tiền, số ngày phải thu và tồn kho, tăng trưởng, kể cả tăng trưởng doanh thu, LN gộp, EBITDA hoạt động (LN HĐKD lõi + khấu hao), LN ròng và dòng tiền HĐKD 4 quý trung bình 3 năm (trung bình cộng 3 mức tăng hằng năm, một năm giảm sâu làm số vọt), tăng trưởng tiền cổ tức trả, vốn chủ sở hữu và tổng tài sản trung bình 3 năm (ứng dụng tính từ số VNDirect, mã APP_), trả cổ tức), mỗi chỉ số có trung vị, tứ phân vị
        và thứ hạng; ngân hàng so với các ngân hàng HOSE trên 9 chỉ số (NPL, nợ quá hạn, bao phủ nợ xấu, NIM, LDR, tăng trưởng cho vay,
        vốn chủ/tài sản, ROAA, ROAE); công ty chứng khoán so với các mã HOSE thuộc ICB cấp 4 Dịch vụ đầu tư trên 5 chỉ số (ROAA, ROAE, biên
        lợi nhuận ròng, cho vay/vốn chủ, vốn chủ/tài sản); bảo hiểm so với các mã bảo hiểm HOSE (gồm cả nhân thọ) trên 5 chỉ số. dinh_vi (doanh nghiệp thường): biên gộp và vòng quay tổng tài sản so với trung vị ngành, gợi ý nhóm chiến lược Porter (khác biệt hóa, chi phí thấp, vượt trội, kẹt ở giữa), chỉ là gợi ý; canh_bao khi mã nằm xa ngoài khoảng của ngành (rào Tukey), nhóm so sánh có thể khác mô hình kinh doanh. thi_phan (doanh nghiệp thường): doanh thu 4 quý của mã trên tổng doanh thu 4 quý của mọi mã HOSE cùng nhóm ngành (không phải thị phần cả thị trường), vùng PIMS (khởi đầu dưới 10%, tăng tốc 10–20%, nguy hiểm 20–35%, chuyển tiếp 35–40%, chi phối từ 40%), một và hai năm trước; chỉ tính ở quý mọi mã cùng ngành đều có số (thieu_quy_moi nêu mã thiếu ở quý mới hơn); trong_tam cùng quý (doanh thu 4 quý tăng từ 10%: quy mô, biên gộp tăng từ 1 điểm %: hiệu quả) và nhac khi ở vùng nguy hiểm mà doanh thu vẫn tăng từ 10% (lợi nhuận dễ chững theo PIMS); thi_phan.bcg: ô ma trận BCG (thị phần tương đối so với mã lớn nhất còn lại, cao từ 1 lần; tăng trưởng doanh thu 4 quý cả ngành, cao từ 10%: Ngôi sao, Dấu hỏi, Bò sữa, Con chó) kèm câu chiến lược và dong_tien (4 quý từ báo cáo tài chính: Ngôi sao cần capex lớn hơn khấu hao, Bò sữa cần tiền kinh doanh dương và trả cổ tức tiền; canh_bao khi không khớp). cau_truc_von (doanh nghiệp thường): tỷ lệ nợ vay ÷ (vay + vốn chủ) so với trung vị ngành cùng quý; vay quá mức từ 15 điểm % trên trung vị (có nguy cơ phá sản khi khả năng trả lãi 4 quý dưới 1,5 lần hoặc âm), còn dư địa khi từ nửa trung vị trở xuống, kèm câu nhắc theo khung cấu trúc vốn tối ưu (CGBA buổi 4). beta_nganh (doanh nghiệp thường, CGBA bài 3.2): beta VNDirect của các mã cùng nhóm bỏ đòn bẩy theo vay ÷ vốn chủ (T = 20%), bình quân theo vốn hóa (beta_khong_no_nganh), rồi tái đòn bẩy theo vay ÷ vốn chủ của mã (beta_theo_nganh), cạnh beta_rieng; chỉ là tham khảo khi beta riêng không đáng tin. mỗi chỉ số của doanh nghiệp thường có nhom (5 nhóm của bài phân tích BCTC, cùng dòng tiền, tăng trưởng). quy_uoc_chuan (doanh nghiệp thường):
        thanh toán hiện thời, thanh toán nhanh (ứng dụng tính từ BCTC), nợ vay ÷ vốn chủ, khả năng trả lãi, nợ vay ÷ EBITDA so với ngưỡng an toàn tối thiểu
        chủ sở hữu chọn (nguong, vuot), riêng với phần so ngành. dupont (doanh nghiệp thường): biên ròng, vòng quay tài sản, đòn bẩy của mã cạnh trung vị ngành, nhân tố
        chính của khoảng lệch ROE (chu_yeu, cau; nhân tố chính là đòn bẩy thì câu nêu vay chịu lãi trên nợ phải trả của mã và ngành,
        vay_tren_no) và nhan cảnh báo khi ROE cao hơn ngành chủ yếu nhờ đòn bẩy. theo_quy: so_quy quý gần nhất (1–8), giá trị của mã
        cạnh trung vị ngành từng quý."""
        return vn_times(data.so_sanh_nganh(ma, so_quy))

    @tool
    def lich_giao_dich(ngay: str | None = None, den_ngay: str | None = None) -> dict:
        """Lịch giao dịch HOSE: ngay (YYYY-MM-DD, mặc định hôm nay) có phiên không và vì sao, phiên trước và sau; có den_ngay thì số phiên
        giữa hai ngày (tính cả hai đầu) và danh sách phiên; kèm ngày nghỉ còn lại, phạm vi, nguồn của lịch. Ngoài phạm vi lịch thì thiếu."""
        return vn_times(data.lich_giao_dich(ngay, den_ngay))

    @tool
    def chuoi_gia_tri(ma: str) -> dict:
        """Chuỗi giá trị của ngành ICB cấp 2 mà mã thuộc về (mọi chuỗi của ngành, không cho biết mã có trong chuỗi hay không): các khâu
        đầu vào – trung gian – đầu ra kèm nguồn, từng yếu tố vĩ mô (chiều 1 tháng, tốt hay xấu cho ngành, trọng số), tỷ trọng tốt/xấu,
        nhận định tổng chỉ khi chuỗi đã duyệt; kèm thong_ke_nganh trên mọi mã HOSE cùng ngành: hiệu suất bình quân theo kỳ và P/E, P/B
        trung vị so với 5 năm. Mã HOSE trong phần chữ được thay bằng [mã]. so_sanh_dai khác null: không có số gần mốc 1 tháng, phép so dài
        hơn 45 ngày (ghi ngày mốc và số ngày), nói rõ khi dùng chiều đó; bắt đầu bằng "số theo quý" là chỉ báo theo quý so với quý trước,
        không phải thiếu số; bắt đầu bằng "tổng 3 tháng" là số xuất nhập khẩu theo tháng của Hải quan (trị giá, lượng hoặc giá bình quân), so tổng 3 tháng với cùng 3 tháng năm trước."""
        return vn_times(data.chuoi_gia_tri(ma))

    @tool
    def van_ban_cong_bo(ma: str, tu_khoa: str | None = None, loai: str | None = None, tu_ngay: str | None = None,
                        bo_qua: int = 0, van_ban_id: str | None = None, trang: int | None = None) -> dict:
        """Văn bản công bố của chính công ty (báo cáo tài chính hợp nhất kèm thuyết minh; nghị quyết, quyết định HĐQT, ĐHĐCĐ), chữ đọc
        trên máy theo từng trang, từ 04/2026. Dùng để biết khoản lãi bất thường đến từ đâu (tu_khoa "thoái vốn", "thu nhập khác",
        "mua rẻ", "doanh thu hoạt động tài chính"), công ty vay ai và bao nhiêu ("vay", tên ngân hàng), HĐQT vừa quyết định gì
        ("quyết định", "nghị quyết", "chuyển nhượng"). Không có tu_khoa: danh sách văn bản, mới nhất trước. Có tu_khoa: các đoạn khớp
        (không phân biệt dấu) kèm số trang và đường dẫn nguồn. loai: bctc hoặc nghi_quyet; tu_ngay: YYYY-MM-DD. Chữ OCR có thể sai số,
        ngày, dấu: trích nguyên văn và ghi trang, không sửa số, nói rõ số nào đọc từ bản quét (ban_quet) và cần đối chiếu PDF gốc.
        chua_tim_het: các văn bản còn trang chưa đọc được hoặc khó đọc, phải nêu khi trả lời là không tìm thấy. Mỗi lần tối đa 12 đoạn; con_nua true thì gọi lại với bo_qua =
        bo_qua_tiep để xem các đoạn sau (ví dụ thuyết minh vay nằm sau bảng cân đối).
        Đọc trọn một trang: van_ban_id (có ở mỗi đoạn và mỗi văn bản) cùng trang. Đoạn khớp có thể bị cắt ngay trước câu quyết định, nên trước khi
        trả lời về điều khoản, điều kiện, bảo đảm, số tiền hay ngày thì mở trọn trang của đoạn đó; câu còn dở ở cuối trang thì mở trang sau."""
        return vn_times(data.van_ban_cong_bo(ma, tu_khoa, loai, tu_ngay, bo_qua, van_ban_id, trang))

    @tool
    def thuyet_minh_gian_tiep(ma: str, chu_de: str | None = None, so_bao_cao: int = 1) -> dict:
        """Thuyết minh gián tiếp trong BCTC đã đọc trên máy: mục cam kết và nợ tiềm tàng (cam kết vốn, tiền thuê theo kỳ hạn, bảo lãnh,
        tranh chấp) và mục giao dịch với bên liên quan (bán, mua, cho vay, số dư), nguyên văn kèm trang, tìm theo tiêu đề mục. Dùng để
        thấy nghĩa vụ ngoài bảng cân đối và giao dịch nội bộ tập đoàn. chu_de: cam_ket hoặc ben_lien_quan (bỏ trống: cả hai); so_bao_cao
        1–3 (báo cáo quý thường lược mục cam kết, có ở báo cáo năm, bán niên). tranh_chap: câu nêu tranh chấp, kiện tụng; công ty có thể
        là bên kiện hoặc bị kiện. Chữ OCR có thể sai số: trích nguyên văn, ghi trang, không sửa số."""
        return vn_times(data.thuyet_minh_gian_tiep(ma, chu_de, so_bao_cao))

    @tool
    def bao_cao_bo_phan(ma: str) -> dict:
        """Thuyết minh Báo cáo bộ phận (VAS 28) trong BCTC năm đã kiểm toán gần nhất đọc trọn trên máy: nguyên văn mục kèm trang; mot_bo_phan
        là câu công ty nói chỉ có một bộ phận; bang là doanh thu, giá vốn, lợi nhuận, tài sản, nợ phải trả theo mảng (lĩnh vực hoặc khu vực), chỉ
        dòng mà các mảng cộng khớp cột Tổng, kèm tỷ trọng, tài sản thuần, LNTT trên tài sản thuần (ty_suat) và so năm trước (so_sanh). Dùng để
        thấy mảng nào tạo lãi, mảng nào ngốn vốn. Chữ OCR có thể sai số: trích nguyên văn, ghi trang; khong_khop là dòng không có số."""
        return vn_times(data.bao_cao_bo_phan(ma))

    @tool
    def chat_luong_bao_cao(ma: str) -> dict:
        """Chất lượng báo cáo của một mã như trên trang mã: F-Score Piotroski (ngân hàng, chứng khoán, bảo hiểm: điểm sức khỏe ngành) và các dấu hiệu
        cần xem kỹ (dồn tích, phải thu, trả trước, XDCB, tiền không sinh lãi, tiền mặt tại quỹ, M-Score Beneish, F-Score Dechow…), mỗi dấu hiệu
        kèm số, quy tắc và có bật hay không. Gồm các thủ thuật kế toán: năm gột rửa (Take a Big Bath), hộp bánh dự phòng (Cookie Jar, ngân
        hàng), lãi đầu tư không về tiền, lãi bán khoản đầu tư một lần lớn (từ 30% lợi nhuận trước thuế năm), thu nhập khác bất thường lớn (bồi thường, lãi mua rẻ…), lãi vay ghi nhận mà không trả, lãi vay vốn hoá lớn (tiền lãi đã trả vượt xa chi phí lãi vay), nợ vay đến hạn trong 12 tháng lớn (vay ngắn hạn gấp 1,5 lần tiền và đầu tư ngắn hạn), vốn ngắn hạn tài trợ tài sản dài hạn (nợ ngắn hạn vượt tài sản ngắn hạn 4 quý liền và có vay ngắn hạn), tài sản dài hạn tăng mà doanh thu chưa theo (gấp từ 1,5 lần sau 3 năm, doanh thu chậm hơn từ 30 điểm %), số dư đẹp đúng ngày chốt năm (nợ vay quý 4 thấp hẳn rồi quay lại), điểm Z Altman vùng nguy hiểm (Altman 4 biến dưới 1,1, kèm Altman 5 biến và Taffler), sở hữu cô đặc quá cao (cổ đông từ 5% cộng lại từ 80%) và lãnh đạo nắm ít cổ phiếu (dưới 5%) khi đã lưu danh sách cổ đông, người nội bộ bán ra trong 3 tháng quanh đợt ESOP (tái cân bằng) khi đã lưu tin giao dịch nội bộ, đổi Chủ tịch HĐQT hay Tổng Giám đốc kèm báo công (LNST quý trước tăng từ 50%) hoặc tắm lớn (quý có tin hay quý sau lỗ, LNST giảm từ 50%, dự phòng ngân hàng tăng từ 50%) khi đã lưu tin nhân sự, sống nhờ tài trợ bên ngoài (3 năm liền CFO + CFI âm và CFF dương);
        công ty chứng khoán: lãi đánh giá lại chiếm phần lớn lợi nhuận và lãi FVTPL, lỗ nằm ở AFS. ghi_chu_nam_tai_chinh khi năm tài chính
        của mã kết thúc cuối quý khác 31/12: F-Score và các dấu hiệu tính theo năm tài chính dựng từ 4 quý, "quý N NTC" là quý thứ N của năm
        tài chính, quý ghi Qn/năm là quý dương lịch."""
        return vn_times(data.chat_luong_bao_cao(ma))

    @tool
    def thuyet_minh(ma: str, ky: str = "quy", so_ky: int = 4) -> dict:
        """Thuyết minh BCTC (Vietcap): doanh thu và chi phí tài chính theo khoản (lãi tiền gửi, cổ tức, thanh lý đầu tư, tỷ giá, khác),
        nợ vay theo loại, tồn kho theo loại, tiền theo loại (tiền mặt tại quỹ, tiền gửi ngân hàng), tài sản cố định, chi phí theo yếu tố; ky "quy" hoặc "nam"."""
        return vn_times(data.thuyet_minh(ma, ky, so_ky))

    @tool
    def dinh_gia_lich_su(ma: str) -> dict:
        """P/E và P/B của chính mã ở mỗi cuối tháng (tự tính từ báo cáo và giá VNDirect): trung vị, tứ phân vị, thấp, cao trong 3 và 5 năm,
        và vị trí hiện tại; để biết P/E hôm nay cao hay thấp so với quá khứ của mã."""
        return vn_times(data.dinh_gia_lich_su(ma))

    @tool
    def tu_doanh(so_phien: int = 60, ma: str | None = None) -> dict:
        """Tự doanh (công ty chứng khoán) trên HOSE theo số VNDirect công bố: so_phien phiên gần nhất có số (60 ≈ 3 tháng, 120 ≈ 6 tháng,
        tối đa 250). Không có ma: tổng mua, bán, ròng toàn sàn và 10 mã mua ròng, 10 mã bán ròng mạnh nhất theo giá trị. Có ma: từng phiên
        của mã đó và tổng. Luôn có khoảng phiên, phiên VNDirect thiếu số, phiên kho chưa tải và số phiên VNDirect đăng chậm."""
        return vn_times(data.tu_doanh(so_phien, ma))

    @tool
    def khoi_ngoai(so_phien: int = 60, ma: str | None = None) -> dict:
        """Khối ngoại (nhà đầu tư nước ngoài) trên HOSE theo số VNDirect công bố, như tu_doanh: so_phien phiên gần nhất có số (60 ≈ 3 tháng,
        120 ≈ 6 tháng, tối đa 250). Toàn sàn là tổng các mã cổ phiếu. Không có ma: 10 mã mua ròng, 10 mã bán ròng mạnh nhất theo giá trị.
        Có ma: từng phiên của mã đó và tổng. Luôn có khoảng phiên, phiên VNDirect thiếu số, phiên kho chưa tải và số phiên chậm.
        Khối ngoại xả tập trung: mã bị bán ròng có ty_trong_ban_rong (phần của mã trong tong_ban_rong_gt, tổng bán ròng của mọi mã bị bán
        ròng trong khoảng) và xa_tap_trung khi từ 10%; bảng Dòng tiền của ứng dụng dùng 20 phiên có số, khoảng ở đây theo lịch HOSE nên có thể lệch đôi chút."""
        return vn_times(data.khoi_ngoai(so_phien, ma))

    @tool
    def cung_chieu(so_phien: int = 20, so_ma: int = 5) -> dict:
        """Mã mà khối ngoại và tự doanh cùng mua ròng (hoặc cùng bán ròng) trên HOSE trong so_phien phiên (1–250) mà cả hai có số theo
        VNDirect; so_ma mã mỗi chiều (1–20), xếp theo tổng ròng hai bên; có khoảng phiên, số phiên bỏ và số phiên chậm."""
        return vn_times(data.cung_chieu(so_phien, so_ma))

    @tool
    def su_kien_doanh_nghiep(ma: str) -> dict:
        """Sự kiện doanh nghiệp: cổ tức, phát hành, đại hội cổ đông, ngày chốt quyền."""
        return vn_times(data.su_kien_doanh_nghiep(ma))

    @tool
    def co_dong_ban_lanh_dao(ma: str) -> dict:
        """Cổ đông lớn và ban lãnh đạo đang nắm cổ phiếu."""
        return vn_times(data.co_dong_ban_lanh_dao(ma))

    @tool
    def giao_dich_noi_bo(ma: str) -> dict:
        """Giao dịch của người nội bộ và người liên quan đã công bố; báo cáo nguồn không có số lượng được đánh dấu thieu_so_luong kèm van_ban, báo cáo đăng ký mà không giao dịch có khong_giao_dich."""
        return vn_times(data.giao_dich_noi_bo(ma))

    @tool
    def danh_sach_vi_mo() -> dict:
        """Danh sách mã chỉ báo vĩ mô đang có (CPI, PMI, lãi suất, tỷ giá, hàng hóa, chỉ số Mỹ…) kèm trạng thái cập nhật."""
        return vn_times(data.danh_sach_vi_mo())

    @tool
    def chi_bao_vi_mo(ma: str, so_diem: int = 24) -> dict:
        """Các quan sát mới nhất của một chỉ báo vĩ mô; lấy mã từ danh_sach_vi_mo."""
        return vn_times(data.chi_bao_vi_mo(ma, so_diem))

    @tool
    def lo_trinh_fed() -> dict:
        """Lộ trình Fed dự kiến (dot plot): trung vị dự báo lãi suất cuối mỗi năm của FOMC kỳ mới nhất so với kỳ trước, thấp–cao,
        dự báo GDP, PCE, PCE lõi, thất nghiệp; biên độ lãi suất mục tiêu hiện hành và EFFR mới nhất."""
        return vn_times(data.lo_trinh_fed())

    @tool
    def gdp_viet_nam(so_nam: int = 10) -> dict:
        """Tăng trưởng GDP thực của Việt Nam từng năm theo World Bank (số thực tế, không có dự báo), năm mới nhất và thứ hạng từ 1996;
        nguyen_tac_vang (bài MAI buổi 1): từng năm GDP thực so với CPI bình quân 12 tháng (World Bank), bao_mon khi CPI không thấp hơn GDP
        (thu nhập thực bị bào mòn), nam_chua_du là năm chưa đủ 12 tháng CPI; lam_phat_binh_quan: CPI bình quân từ đầu năm và lạm phát
        cơ bản bình quân do Cục Thống kê công bố, mỗi năm lấy tháng mới nhất (so_thang = 12 là cả năm)."""
        return vn_times(data.gdp_viet_nam(so_nam))

    @tool
    def nhom_chi_bao_vi_mo() -> dict:
        """Chỉ báo vĩ mô Việt Nam theo ba nhóm của bài MAI buổi 1: dẫn dắt (PMI, bán lẻ so cùng kỳ, chênh lệch TPCP 10 năm − liên ngân hàng
        1 tháng, tín dụng so cuối năm trước với truoc là cùng tháng năm trước), trùng (sản xuất công nghiệp World Bank, container qua cảng, bán lẻ lũy kế từ đầu năm đã trừ giá với truoc là lũy kế đến tháng trước) và trễ (GDP theo năm, CPI so cùng kỳ, thất nghiệp theo quý với truoc là
        quý trước); mỗi chỉ báo có gia_tri, ngay, truoc (kỳ trước), huong (tang, giam, ngang so với kỳ trước, không phải tốt hay xấu);
        chỉ báo chưa có số thì gia_tri trống kèm ly_do."""
        return vn_times(data.nhom_chi_bao_vi_mo())

    @tool
    def truyen_dan_tien_te() -> dict:
        """Lãi suất ngắn–dài và truyền dẫn tiền tệ (bài MAI buổi 1): lai_suat_ngan_dai là chênh lệch lợi suất TPCP 10 năm − liên ngân hàng
        qua đêm và 1 tháng theo từng ngày có đủ ba số (60 ngày gần nhất), dao_nguoc khi chênh âm, canh_bao khi đang đảo ngược;
        truyen_dan: M2 so cuối năm trước và so cùng kỳ (chỉ giữa các tháng cùng phương pháp, từ 10/2025;
        không so được thì có ly_do_cung_ky), liên ngân hàng qua đêm và 1 tháng so với 20 phiên trước, OMO bơm 5 phiên so với 5 phiên trước
        (bơm ròng chỉ khi kho đủ lịch sử đáo hạn), nhan nới lỏng/thắt chặt/trung tính theo ngưỡng ±0,5 điểm của lãi suất 1 tháng
        do chủ sở hữu đặt; tin_dung_tien_mat (bài MAI buổi 3): tín dụng và M2 cùng so với cuối năm trước theo tháng, chenh, canh_bao khi
        tín dụng nhanh hơn M2 từ 3 điểm %, và tỷ lệ tiền mặt trên M2. Chỉ mô tả, không khuyến nghị."""
        return vn_times(data.truyen_dan_tien_te())

    @tool
    def hanh_lang_lai_suat() -> dict:
        """Hành lang lãi suất điều hành của Ngân hàng Nhà nước (bài MAI buổi 3): tran là lãi suất tái cấp vốn kèm quyết định (ngay_lech: ngày áp
        dụng NHNN ghi sớm hơn ngày quyết định), tai_chiet_khau, omo (lãi suất mua kỳ hạn gần nhất), san (phiên bán tín phiếu gần nhất, thiếu thì
        có ly_do_san), 20 phiên qua đêm gần nhất so với trần, nhan căng thẳng khi vượt trần từ 10/20 phiên theo ngưỡng chủ sở hữu đặt, số phiên
        vượt trần của từng kỳ hạn và tỷ lệ dự trữ bắt buộc tiền đồng. Chỉ mô tả, không khuyến nghị."""
        return vn_times(data.hanh_lang_lai_suat())

    @tool
    def ap_luc_ty_gia() -> dict:
        """Áp lực tỷ giá USD/VND, cán cân thanh toán quốc tế và dự trữ ngoại hối Việt Nam (bài MAI buổi 4). ap_luc: nhan ghép dấu hiệu dẫn dắt (lãi suất liên
        ngân hàng 1 tuần thấp hơn SOFR từ 10/20 phiên, hoặc tỷ giá Vietcombank cách trần dưới 1%) với nhãn cán cân của quý mới nhất; thiếu số thì có
        ly_do. chenh_lai_suat: lãi suất liên ngân hàng trừ SOFR theo kỳ hạn, âm là giữ USD có lợi hơn. can_can.quy: từng quý từ 2022, tỷ USD, nen_tang là
        vãng lai cộng vốn và tài chính; nhan: nền tảng yếu (nen_tang âm), nghi găm giữ, vốn chảy ngầm (nen_tang dương mà tong_the âm), thặng dư. loi_sai_sot so với
        trung vị các quý trước vì âm ở hầu hết các quý. du_tru: theo tháng, không gồm vàng, thang_nhap_khau là số tháng nhập khẩu trang trải được.
        lam_phat: CPI Việt Nam trừ CPI Mỹ so cùng kỳ từng tháng, nhãn trên 12 tháng gần nhất, usd_vnd là mức đổi tỷ giá so cùng kỳ, lien_he là hệ số tương
        quan từ 2013; chỉ là bối cảnh dài hạn, không nằm trong nhãn ap_luc.
        Chỉ mô tả số đã công bố, không dự báo tỷ giá, không khuyến nghị."""
        return vn_times(data.ap_luc_ty_gia())

    @tool
    def tai_khoa() -> dict:
        """Tài khóa Việt Nam và phối hợp với tiền tệ (bài MAI buổi 3): thu, chi ngân sách và vốn đầu tư từ ngân sách lũy kế từ đầu năm theo
        báo cáo hằng tháng của Cục Thống kê (số tiền, % dự toán hay kế hoạch năm, % so cùng kỳ), 12 tháng gần nhất; giai_ngan là tiến độ so
        với cùng kỳ năm trước; nhan mở rộng/trung tính/thắt chặt theo ngưỡng chủ sở hữu đặt (tổng chi và đầu tư cùng tăng từ 10%: mở rộng,
        cùng giảm: thắt chặt); phoi_hop ghép với nhãn tiền tệ. Số thiếu thì không có khóa đó. no_cong: nợ công, nợ Chính phủ, nợ nước ngoài của quốc
        gia so với GDP từng năm theo Bộ Tài chính (trang_thai: thuc_hien, dieu_chinh, so_bo, uoc_tinh; hai số là khoảng ước tính), khoảng cách tới
        trần của Quốc hội (cach_tran, điểm %), nhac khi số đã cũ, và nuoc_ngoai_khu_vuc_cong của World Bank (tỷ USD, % GDP), chỉ là một phần của
        nợ công. Chỉ mô tả, không khuyến nghị."""
        return vn_times(data.tai_khoa())

    @tool
    def bon_cu_soc() -> dict:
        """Bốn cú sốc cung – cầu (bài MAI buổi 3) và GDP, CPI bình quân từng quý của Việt Nam (Cục Thống kê, so cùng kỳ): mỗi quý, mỗi năm xếp theo
        hướng đổi so với kỳ liền trước: cầu tích cực (GDP tăng, CPI tăng), cầu tiêu cực (cùng giảm), cung tiêu cực (GDP giảm, CPI tăng), cung tích cực
        (GDP tăng, CPI giảm); đổi dưới 0,5 điểm (ngưỡng chủ sở hữu đặt) là không rõ kèm ly_do. Chỉ nhìn hướng số, không biết nguyên nhân, không
        dự báo."""
        return vn_times(data.bon_cu_soc())

    @tool
    def dong_ho_dau_tu() -> dict:
        """Đồng hồ đầu tư bốn pha (bài MAI buổi 5) của Việt Nam: phục hồi (GDP tăng, CPI giảm), tăng nóng (cùng tăng), đình lạm (GDP giảm, CPI tăng), suy
        thoái (cùng giảm), theo hướng đổi so với kỳ liền trước như bon_cu_soc. hien_tai: pha của quý mới nhất; đổi dưới 0,5 điểm (ngưỡng chủ sở hữu đặt)
        thì pha là null, chỉ có nghieng và ly_do. cac_pha: tài sản và ngành theo bài học. nganh: kết quả thật từng ngành HOSE trong các năm của mỗi pha:
        hon/so_nam là số năm hơn trung vị thị trường, chenh là điểm %, ro=false là năm chỉ nghiêng về pha đó, bai_neu là ngành bài có nêu. Mỗi pha chỉ vài
        năm và thiếu mã đã hủy niêm yết. chuoi_theo_pha: với mỗi pha, các ngành bài nêu kèm hon/so_nam (null: chưa có năm nào) và mọi chuỗi giá trị của
        ngành như chuoi_gia_tri đọc hôm nay: ty_trong tốt/xấu/trung tính/chưa đánh giá, dang_tot và dang_xau là các yếu tố đang tốt, đang xấu, nhan chỉ có
        ở chuỗi đã duyệt; chuoi rỗng là ngành chưa có chuỗi; pha_mac_dinh là pha của quý mới nhất hoặc pha nó nghiêng về (ro=false). Đối chiếu quá khứ,
        không dự báo, không gợi ý tỷ trọng."""
        return vn_times(data.dong_ho_dau_tu())

    @tool
    def xuat_nhap_khau(so_thang: int = 6) -> dict:
        """Xuất nhập khẩu theo tháng của Cục Hải quan (mỗi tháng là bản tốt nhất đã công khai: chính thức, rồi điều chỉnh, rồi sơ bộ; ban_thang ghi bản của từng tháng, nhiều bản là các mặt hàng khác bản): các mặt hàng chuoi_gia_tri đang dùng (dược phẩm,
        nguyên phụ liệu dược phẩm, sắt thép, chất dẻo, than nhập khẩu; dệt may, sắt thép, cao su, phân bón xuất khẩu). thang là các tháng
        (ngày cuối tháng), mỗi dòng có so theo đúng thứ tự đó (null: tháng chưa có trong kho), don_vi là USD, tấn hoặc USD/tấn (giá bình quân =
        trị giá ÷ lượng, mọi loại trong nhóm), ba_thang là tổng 3 tháng gần nhất so với cùng 3 tháng năm trước (thay_doi dạng thập phân,
        0,05 là 5%), như chuoi_gia_tri đọc; ba_thang null thì ly_do nói thiếu gì; cu=true là số mới nhất đã quá 75 ngày; chuoi là các chuỗi
        giá trị dùng số đó. so_thang: số tháng (mặc định 6, tối đa 24, không quá số đã có). Chỉ là số đã công bố, không dự báo."""
        return vn_times(data.xuat_nhap_khau(so_thang))

    @tool
    def su_kien_vi_mo(nhom: str | None = None) -> dict:
        """Sự kiện vĩ mô → ngành (bài MAI buổi 5): với một nhóm biến vĩ mô, mọi chuỗi giá trị chịu tác động, ở khâu nào (dau_vao, trung_gian,
        dau_ra), biến tăng là tốt hay xấu cho chuỗi (khi_tang), trọng số, chiều 1 tháng của chỉ báo và tác động hiện tại (tac_dong), như
        chuoi_gia_tri đọc. nhom: lai_suat, ty_gia, gia_dau, cau_trong_nuoc, xuat_nhap_khau (số xuất nhập khẩu theo tháng của Hải quan, so tổng 3 tháng với cùng kỳ năm trước), khac (hàng hóa, cước và chỉ báo khác); bỏ trống để lấy cả sáu nhóm.
        dem đếm số dòng theo tác động. so_sanh_dai: phép so dài hơn 45 ngày, chỉ báo theo quý so với quý trước, hoặc tổng 3 tháng so với cùng 3 tháng năm trước. Chuỗi chưa duyệt vẫn có, kèm da_duyet. Không nêu mã; mã trong chữ là [mã]. Không phải dự báo."""
        return vn_times(data.su_kien_vi_mo(nhom))

    @tool
    def tuong_quan_nganh() -> dict:
        """Tương quan và beta của từng ngành ICB cấp 2 trên HOSE với VN-Index, khung 250 và 500 phiên (bài MAI buổi 5). nhan theo tương quan 250 phiên và
        ngưỡng chủ sở hữu đặt: từ 0,8 tấn công, tối đa 0,6 phòng thủ, còn lại trung gian; ngành dưới 5 mã không gắn nhãn, có ly_do_nhan. phien_giam: mức
        đổi bình quân (%) của ngành và của VN-Index trong các phiên VN-Index giảm từ 1%. den_ngay là phiên cuối có đủ số của ngành. Mô tả quá khứ,
        không khuyến nghị."""
        return vn_times(data.tuong_quan_nganh())

    @tool
    def dieu_chinh_hay_dao_chieu() -> dict:
        """VN-Index từ đầu năm, cách đỉnh 1 năm, giảm sâu nhất từ đỉnh và vùng giảm theo quy ước, cạnh chiều lãi suất 6 tháng. Chỉ mô tả."""
        return vn_times(data.dieu_chinh_hay_dao_chieu())

    @tool
    def du_no_cho_vay(so_quy: int = 8) -> dict:
        """Dư nợ cho vay (margin, gồm cả ứng trước tiền bán) của mọi công ty chứng khoán trên VNDirect theo quý từ 2021, tổng cả ngành: số tiền, số lần so với
        vốn chủ, đổi so với quý trước, VN-Index trong quý, mức cao nhất từ 2021; quy_dang_cho là quý mới chưa đủ công ty có số;
        dot_giam_tu_15 là các đợt VN-Index giảm từ 15% kể từ 2021 kèm tỷ lệ đã biết lúc ở đỉnh. Không có số từng công ty."""
        return vn_times(data.du_no_cho_vay(so_quy))

    @tool
    def day_mot_nam() -> dict:
        """VN-Index ở đáy 1 năm: chỉ số đang cách đáy và đỉnh 1 năm bao nhiêu, và sau những lần trước về đáy 1 năm (từ 2000) thì 20, 60, 120, 250 phiên sau
        ra sao, cạnh ngày thường và cạnh lúc đang giảm mà chưa thủng đáy; kèm từng lần và số lần còn giảm thêm hơn 10%. Mô tả quá khứ, không dự báo."""
        return vn_times(data.day_mot_nam())

    @tool
    def muc_roi_ca_san() -> dict:
        """Mức rơi của cả sàn HOSE: mã đứng giữa và tỷ lệ mã đã giảm từ 30%, 50%, 70% so với đỉnh 1 năm của chính nó, cạnh VN-Index và cạnh các đáy trước
        từ 2018; số mã giảm sát sàn phiên gần nhất, phiên nhiều nhất trong 60 phiên và số phiên bán tháo từng năm. Không nêu mã. Mô tả, không dự báo."""
        return vn_times(data.muc_roi_ca_san())

    @tool
    def ma_roi_sau(ma: str | None = None) -> dict:
        """Mã đã rơi sâu thì sau đó ra sao: mua khi VN-Index thấp hơn đỉnh 1 năm từ 15%, ba nhóm mã theo mức đã giảm (dưới 30%, 30 đến dưới 50%, từ 50%) sau
        250 phiên lời lỗ thế nào và bao nhiêu lượt có lúc mất thêm từ 30%, theo hai cách mua (một lần, mua rải). Có ma thì thêm mức giảm và nhóm của mã đó;
        tỷ lệ mất thêm của mã chỉ có khi VN-Index cũng đang thấp hơn đỉnh từ 15%. Mô tả quá khứ, không dự báo, không phải danh sách nên mua."""
        return vn_times(data.ma_roi_sau(ma))

    @tool
    def chien_su(so_tin: int = 15) -> dict:
        """Chiến sự Trung Đông: tiêu đề tin mới nhất kèm số báo cùng đưa; giá dầu, vàng, Bitcoin, USD/VND, DXY so với trước 01/01/2027; nhóm dầu khí trên HOSE
        từng phản ứng ra sao khi dầu biến động mạnh. Mô tả, không dự báo."""
        return vn_times(data.chien_su(so_tin))

    @tool
    def chi_so_chau_a() -> dict:
        """Các chỉ số chứng khoán châu Á mới nhất."""
        return vn_times(data.chi_so_chau_a())

    @tool
    def gia_vang() -> dict:
        """Giá vàng trong nước mới nhất (mua, bán)."""
        return vn_times(data.gia_vang())

    @tool
    def gia_vang_lich_su(loai: str | None = None, so_ngay: int = 30) -> dict:
        """Lịch sử giá mua vàng trong nước theo ngày (đồng/chỉ, Phú Quý và Ngọc Thịnh); không kèm loai thì trả danh sách loại vàng."""
        return vn_times(data.gia_vang_lich_su(loai, so_ngay))

    @tool
    def quy_mo(ma: str | None = None, so_ngay: int = 30) -> dict:
        """Quỹ mở trên Fmarket: không kèm ma thì trả danh sách quỹ và NAV mới nhất; có ma thì NAV, hồ sơ (phí, loại, công ty quản lý,
        lợi nhuận công bố), lịch sử NAV và danh mục quỹ đã công bố."""
        return vn_times(data.quy_mo(ma, so_ngay))

    @tool
    def omo(so_phien: int = 5) -> dict:
        """Kết quả nghiệp vụ thị trường mở (OMO) của Ngân hàng Nhà nước, các phiên mới nhất."""
        return vn_times(data.omo(so_phien))

    return server


def main() -> None:
    build_server().run()


if __name__ == "__main__":
    main()
