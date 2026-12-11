# GEMINI.md — Quy tắc bất biến cho dự án Color & Learn

1. **Khung tọa độ gốc**: Tỷ lệ ngang chuẩn `1280 × 800px` (`aspect-ratio: 16 / 10`), co giãn tỷ lệ đồng đều (`scale`) theo màn hình ngang (mobile landscape, tablet, desktop) mà không xô lệch vị trí tương đối.
2. **Vùng chạm tối thiểu**: Mọi nút bấm, thẻ tương tác và công cụ tô màu phải có vùng chạm tối thiểu `56px × 56px` trên khung tọa độ gốc.
3. **Design Tokens**: Cấm hardcode mã màu hoặc cỡ chữ ngoài `design-tokens.css`. Mọi màu bề mặt (`surface/*`), chữ (`text/*`), 7 màu cọ tô (`paint/*`), 5 biến thể nút bấm 3D Bevel (`positive`, `cta`, `secondary`, `neutral`, `danger`), `space/*`, `radius/*` và 9 class Typography phải dùng biến từ `design-tokens.css`.
4. **Minh họa & SVG**: Cấm dùng CSS thuần vẽ lại minh họa phức tạp (`ARTWORK_LAYER` / `Isolation_Mode`); bắt buộc tách thành thẻ `<svg>` hoặc `<img>` theo đúng tọa độ `bounds` (`x, y, w, h`).
5. **Nút bấm 3D Bevel**: Viền trắng `3px`, bóng đổ đáy `5px`, vệt sáng bóng (`gloss`) phía trên và hiệu ứng nhấn lún `translateY(3px)`.
