# Thị phần trong ngành và vùng PIMS

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 3 (Long Phan), mục 6.2, mô hình PIMS (Profit Impact of Market Strategy).

## Mục tiêu

Bài giảng cho rằng lợi nhuận biến động theo thị phần như sau:
- **Dưới 10%:** khởi đầu.
- **10–20%:** tăng tốc.
- **20–35%:** "vùng nguy hiểm". Đối thủ lớn đáp trả bằng giá và khuyến mại, lợi nhuận chững lại.
- **Trên 40%:** chi phối, lợi nhuận bùng nổ.

Ứng dụng đặt mỗi doanh nghiệp thường vào một vùng, dựa trên số liệu công khai.

## Cách tính

- **Thị phần** bằng doanh thu thuần 4 quý (`NET_SALES_TR`, VNDirect) của mã, chia cho tổng doanh thu thuần 4 quý của mọi mã HOSE cùng nhóm ngành, tính cả mã đó.
- **Nhóm ngành** dùng đúng nhóm của Trung vị ngành (`sector_compare._group`): ICB cấp 4 nếu có đủ mã cùng nhóm, nếu không thì cấp 3, cuối cùng là cấp 2.
- **Không tính cho** ngân hàng, công ty chứng khoán và bảo hiểm có bộ chỉ số riêng.
- **Năm vùng.** Chủ sở hữu chọn tách khoảng 35–40%, khoảng bài không nhắc, thành vùng riêng.

  | Thị phần | Vùng |
  |---|---|
  | dưới 10% | Khởi đầu |
  | 10% đến dưới 20% | Tăng tốc |
  | 20% đến dưới 35% | Vùng nguy hiểm |
  | 35% đến dưới 40% | Chuyển tiếp |
  | từ 40% | Chi phối |

- **Khi thiếu số (chủ sở hữu chọn):** nếu một mã cùng ngành thiếu doanh thu, tổng ngành bị nhỏ đi và thị phần bị đẩy lên. Vì vậy một quý chỉ được tính khi mọi mã cùng ngành đều có doanh thu.
  - Ứng dụng dùng quý mới nhất thỏa điều kiện này, trong 4 quý gần nhất mà mã có doanh thu.
  - Nếu phải dùng quý cũ hơn, `thieu_quy_moi` ghi quý mới nhất và các mã còn thiếu ở quý đó.
  - Nếu không quý nào thỏa, ứng dụng ghi "thiếu" kèm tên các mã thiếu.
- **Xu hướng (chủ sở hữu chọn):** thêm thị phần cùng quý của một năm trước và hai năm trước. Mỗi mốc dùng cùng nhóm mã và cùng quy tắc thiếu số.

## Hiển thị

- **API** `/fairvalue/ratios/{mã}`: `sector.share`.
- **Web:** một dòng dưới dòng Định vị chiến lược, ở bảng chỉ số theo quý của doanh nghiệp thường. Dòng này kèm ghi chú giới hạn.
- **MCP** `so_sanh_nganh`: trường `thi_phan`.

## Giới hạn ghi trên giao diện

- Đây là thị phần trong nhóm niêm yết HOSE, không phải thị phần của cả thị trường. Doanh nghiệp chưa niêm yết, doanh nghiệp niêm yết sàn khác và hàng nhập khẩu đều không được tính.
- Nhóm ngành ICB có thể gộp nhiều mô hình kinh doanh khác nhau.

## Số khi làm

Số đếm trên kho dữ liệu ngày 15/12/2026, quý 3/2026:
- Cả 363 doanh nghiệp thường có nhóm ngành đều tính được.
- 159 mã dùng quý mới nhất, 156 mã lùi 1 quý, 48 mã lùi 3 quý. Lý do lùi: một số mã cùng ngành mới có vài chỉ số quý 3 trên VNDirect.
- Ví dụ trong bài: HPG khoảng 75% (chi phối), DHG khoảng 32% (vùng nguy hiểm).

## Nhắc khi đẩy quy mô trong vùng nguy hiểm (chủ sở hữu chọn, 15/12/2026)

Ghép Thị phần với Trọng tâm chiến lược (`2026-12-15-trong-tam-chien-luoc-design.md`).

- **Trọng tâm cùng quý:** tính ở đúng quý dùng cho thị phần, từ chỉ số VNDirect của mã.
  - Doanh thu 4 quý so cùng kỳ (`NET_SALES_TR_GRYOY`) tăng từ 10% là quy mô.
  - Biên gộp 4 quý (`GROSS_MARGIN_TR`) tăng từ 1 điểm % so với cùng quý năm trước là hiệu quả.
  - Ngưỡng bằng ngưỡng của bảng số tài chính; có test giữ hai nơi bằng nhau.
- **Khi nào nhắc:** mã ở vùng nguy hiểm (20–35%) và doanh thu tăng từ 10%, tức nhãn "Quy mô" hoặc "Cả hai".
- **Nội dung nhắc:** ghi tăng trưởng doanh thu và thay đổi biên gộp. Thiếu biên gộp cùng kỳ thì ghi "chưa có số cùng kỳ". Lời nhắc nêu rằng theo PIMS, đối thủ lớn dễ đáp trả bằng giá và khuyến mại, chi phí giành khách tăng, lợi nhuận dễ chững.
- **Hiển thị:** trên web là nhãn cảnh báo ngay sau dòng Thị phần trong ngành; trên MCP `so_sanh_nganh` là hai trường `thi_phan.trong_tam` và `thi_phan.nhac`.

Khi làm, toàn sàn có 26 mã ở vùng nguy hiểm, trong đó 19 mã bị nhắc. Trong các mã đang theo dõi có 9 mã ở vùng nguy hiểm, 8 mã bị nhắc.
