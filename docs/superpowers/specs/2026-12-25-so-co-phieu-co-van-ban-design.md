# Số cổ phiếu lưu hành: nhận số HOSE khi có văn bản xác nhận

Chủ sở hữu duyệt 25/12/2026. Bổ sung quy tắc số cổ phiếu lưu hành của [Định giá tham khảo](2026-10-26-dinh-gia-tham-khao-design.md).

## Vấn đề
Số đang giữ chỉ đổi khi HOSE và VNDirect cùng ra một số mới. Khi VNDirect chậm, số cũ bị giữ lại dù HOSE đã đúng. Ngày 25/12/2026 có 2 mã:

| Mã | Đang giữ (= VNDirect) | HOSE | Văn bản công bố |
| --- | ---: | ---: | --- |
| MBB | 10.068.749.885 | 10.268.630.600 | Tin 2519801 (08/12/2026): đã phân phối 199.880.715 cổ phiếu; cộng với số đang giữ bằng đúng số HOSE |
| SHB | 5.343.703.838 | 5.322.306.454 | Tin 2522829 (18/12/2026): số lưu hành sau đợt chào bán là 5.322.306.454 |

Cũng không thể luôn tin HOSE: tháng 11/2026 HOSE ghi chậm cổ phiếu thưởng của TCB.

## Quy tắc
Chỉ xét mã đang theo dõi có `shares_check.decision = "conflict"`. Lượt 20:00 lấy tin VNDirect 120 ngày gần nhất và chỉ dùng các văn bản của **ngày công bố mới nhất** trong hai loại:
- báo cáo (hoặc hiệu chỉnh báo cáo) kết quả chào bán, phát hành cổ phiếu, mua lại cổ phiếu;
- thông báo thay đổi số lượng cổ phiếu có quyền biểu quyết đang lưu hành.

Bỏ nghị quyết, công văn của UBCKNN và tin trái phiếu. PDF đính kèm tin HOSE được đọc trên máy (OCR), 4 trang đầu.

Số HOSE được nhận khi đúng **đến từng cổ phiếu** theo một trong ba cách:
1. `ghi_dung_so`: văn bản ghi số lưu hành **sau** đợt bằng số HOSE.
2. `bang_thay_doi`: dòng cuối của bảng "trước, thay đổi, sau" có trước ± thay đổi = sau, và số sau bằng số HOSE.
3. `cong_so_phan_phoi`: số đang giữ + tổng số đã phân phối của các báo cáo trong ngày đó = số HOSE.

Không nhận khi:
- Văn bản chỉ ghi số HOSE là số lưu hành mà không cho biết đó là số sau đợt. Báo cáo của FPT ghi số trước đợt chỉ là "Số lượng cổ phiếu đang lưu hành", nên số trùng có thể là số cũ.
- Các văn bản cùng ngày ghi nhiều số sau đợt khác nhau.
- Văn bản mới nhất không đọc được. Không lùi về văn bản cũ hơn, vì số trong đó có thể đã lỗi thời.

Khi không nhận, số đang giữ và `conflict` giữ nguyên.

## Lưu và hiển thị
- Chữ của từng văn bản lưu ở `data/share-docs/<mã tin>.json`, mỗi tin đọc một lần. Lỗi mạng không lưu gì và lượt sau đọc lại.
- Khi nhận: `shares_outstanding` = số HOSE, `shares_check.decision = "document"`, và `shares_document` ghi số, mã tin, ngày, tiêu đề, liên kết, cách xác nhận. Lần đồng bộ sau mang `shares_document` theo chừng nào số đang giữ và số HOSE còn bằng số đó.
- Định giá tham khảo coi số có văn bản như số đã đối chiếu, với `shares_basis = "van_ban"`; trang mã ghi "số lưu hành HOSE ghi, có văn bản công bố xác nhận", kèm ngày, tiêu đề, liên kết tới tin trên hsx.vn và cách xác nhận.
- Ngày mâu thuẫn bắt đầu lưu ở `shares_conflict_since`. Quá 14 ngày mà chưa văn bản nào xác nhận thì Tình trạng hệ thống (và Nhắc lỗi) báo từng mã với
  số HOSE, số VNDirect và số đang giữ. Mã mâu thuẫn từ trước khi có ngày này được tính từ lần đồng bộ kế tiếp.

## Bổ sung: hai nguồn đều có thể chậm (chủ sở hữu duyệt cùng ngày)
Rà 59 mã: còn 2 mã dùng số ước tính từ lợi nhuận ÷ EPS, cả hai vì HOSE chậm hơn VNDirect. DPR (thưởng 1:1): báo cáo kết quả 14/12 ghi đúng số
VNDirect 173.771.864. CMG (cổ tức cổ phiếu 10%, ngày 23/12): 256.181.099 bằng số HOSE × 1,1, còn số ước tính cao hơn 24%. Áp cách ước tính cho 56 mã
đã có số đúng: lệch trung vị 4,9%, 12 mã trên 10%, nhiều nhất 41%.

Các điểm dưới đây thay cho phần "chỉ xét conflict" và "nhận số HOSE" ở trên:
1. Xét mọi mã có số HOSE và số VNDirect lệch nhau quá 0,1%. Văn bản mới nhất xác nhận nguồn nào thì nhận số nguồn đó, vẫn đúng đến từng cổ phiếu;
   `shares_document` ghi thêm `nguon` và số của nguồn chậm (`other`). Nguồn chậm đổi sang số khác thì văn bản hết hiệu lực và mã được xét lại.
2. Văn bản công bố trước ngày không hưởng quyền gần nhất không xác nhận gì, vì chưa biết đợt đó (thông báo tháng 8 của CMG ghi đúng số cũ của HOSE).
3. Chưa có văn bản: nhận số VNDirect khi bằng số HOSE nhân tỷ lệ các đợt cổ phiếu thưởng, cổ tức cổ phiếu đã qua ngày không hưởng quyền trong 120
   ngày (`shares_issue`, `decision = "issue"`), vì giá đã điều chỉnh từ ngày đó. Đợt phải trả tiền thì cần văn bản.
4. Thứ tự số cổ phiếu của Định giá tham khảo: hai nguồn cùng ghi, văn bản, đợt phát hành (`dot_phat_hanh`), số đã lưu khi không có EPS, cuối cùng mới
   là ước tính từ EPS, kèm câu cho biết cách này thường lệch bao nhiêu.
5. `shares_conflict_since` và cảnh báo quá 14 ngày tính cho cả hai chiều.
6. (Chủ sở hữu duyệt 26/12/2026) HOSE và VNDirect cùng ghi một số, đúng đến từng cổ phiếu, thì nhận số đó dù số đang giữ chỉ chênh dưới 0,1%. Hai
   nguồn chỉ gần bằng nhau (chênh không quá 0,1%) thì số đang giữ vẫn giữ khi nó cũng nằm trong mức đó so với số HOSE.
7. (Chủ sở hữu yêu cầu 28/12/2026) Dòng `share-docs-sync` của nhật ký tách `by_issue` (đang dùng số VNDirect theo tỷ lệ đợt phát hành, còn chờ văn bản)
   khỏi `kept` (vẫn giữ số cũ, chưa rõ nguồn nào đúng); trước đó cả hai đều đếm vào `kept`.
