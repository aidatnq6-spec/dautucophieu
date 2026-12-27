# Rủi ro khi mua thêm (27/12/2026)

Bước 2 của Bài 06, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: "Chỉ được phép tăng khối lượng, tuyệt đối không được phép tăng rủi ro."

- Chỉ hiện khi mã đang nắm. `GET /internal/buy-check/{mã}/{số tiền}` thêm `held`: số cổ phiếu và giá vốn bình quân của mã đó, từ sổ. Dữ liệu cá nhân, chỉ đi giữa ứng dụng và trình
  duyệt của chủ sở hữu, không gửi AI.
- Tại mức dừng lỗ đang chọn ở Khối lượng theo mức chịu lỗ: kết quả của cả vị thế so với giá vốn, trước và sau khi mua thêm.
  Trước = số đang nắm × (mức − giá vốn). Sau = Trước − số mua thêm × (giá nhập − mức).
- Trước đang lời: nêu số cổ phiếu mua thêm nhiều nhất để cả vị thế vẫn không lỗ khi về mức đó (tròn lô 100). Lệnh vượt thì báo.
- Trước đã lỗ: nêu lỗ tăng thêm bao nhiêu; mọi lệnh mua thêm đều làm lỗ ở mức đó lớn hơn.
- Không chặn lệnh, không khuyên. Chưa gồm phí, thuế bán và cổ tức tiền đã nhận.
