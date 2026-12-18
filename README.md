# Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN

> **Nhóm chuyên môn:** Hạ tầng Cloud, VPS, DevOps & SecOps | **Kho độc lập:** `vbc-official/ops-s3-r2-object-storage-cdn` | **Giấy phép:** MIT

Chuyển đổi lưu trữ tệp tin (ảnh, video, tài liệu, hóa đơn) từ ổ đĩa cục bộ VPS sang Object Storage chuẩn S3 hoặc Cloudflare R2: phân tách Public Bucket (qua CDN) và Private Bucket (truy cập bằng Presigned URL ngắn hạn), cấu hình CORS và chính sách bảo mật.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Hệ thống đang lưu ảnh/tài liệu người dùng trực tiếp trong thư mục uploads/ trên VPS, gây đầy ổ cứng và không thể mở rộng nhiều server.
- Cần tiết kiệm chi phí băng thông (Egress) bằng Cloudflare R2 kết hợp CDN.
- Cần bảo vệ tệp nhạy cảm (CCCD, hợp đồng, hóa đơn PDF) chỉ cho phép người có quyền tải xuống qua liên kết có thời hạn.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `ops-s3-r2-object-storage-cdn` để thực hiện: Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- AWS S3 / Cloudflare R2 Security Best Practices (Block Public Access cho Private Bucket, Least Privilege IAM Policy).
- Presigned URL / Signed Cookie Specification cho ủy quyền tải lên/tải xuống tạm thời.
- Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 & Nghị định 356/2025/NĐ-CP (tài liệu định danh, hợp đồng không được để truy cập công khai không xác thực).

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Nhà cung cấp Object Storage** | Cloudflare R2, AWS S3, DigitalOcean Spaces hoặc MinIO self-hosted. |
| **Phân loại tệp công khai và riêng tư** | Nhóm tệp công khai (avatar, ảnh sản phẩm) và nhóm tệp riêng tư (hợp đồng, chứng từ, bài học trả phí). |
| **Giới hạn upload từ trình duyệt** | Định dạng MIME cho phép, dung lượng tối đa và danh sách domain Frontend cần cấu hình CORS. |
| **Thời hạn hiệu lực Signed URL** | Ví dụ 60-300 giây cho upload và 5-15 phút cho tải xuống tài liệu nhạy cảm. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Nhà cung cấp Object Storage": "<Cloudflare R2, AWS S3, DigitalOcean Spaces hoặc >",
  "Phân loại tệp công khai và riêng tư": "<Nhóm tệp công khai (avatar, ảnh sản phẩm) và nhó>",
  "Giới hạn upload từ trình duyệt": "<Định dạng MIME cho phép, dung lượng tối đa và da>",
  "Thời hạn hiệu lực Signed URL": "<Ví dụ 60-300 giây cho upload và 5-15 phút cho tả>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Tạo hai Bucket tách biệt (Public Assets và Private Docs)
  - Tạo bucket công khai (ví dụ media-public) gắn Custom Domain qua Cloudflare CDN để tận dụng cache toàn cầu và bật Block listing.
  - Tạo bucket riêng tư (ví dụ docs-private) với thiết lập Block All Public Access tuyệt đối; không gắn domain công khai trực tiếp.

### Bước 2: Tạo Access Key theo nguyên tắc tối thiểu đặc quyền
  - Tạo API Token / IAM User chỉ có quyền đọc/ghi (s3:GetObject, s3:PutObject, s3:DeleteObject) đúng trên 2 bucket của ứng dụng, không dùng Root Key.
  - Lưu Access Key ID và Secret Access Key vào Secret Manager / biến môi trường server, tuyệt đối không đưa xuống Frontend.

### Bước 3: Cấu hình CORS và quy trình Direct Upload qua Presigned PUT URL
  - Cấu hình CORS trên bucket chỉ cho phép các Origin hợp lệ (https://app.example.com) với phương thức PUT/GET cần thiết.
  - Backend tạo Presigned PUT URL (giới hạn Content-Type, Content-Length tối đa và thời hạn 120 giây) để trình duyệt tải thẳng lên S3/R2 mà không làm nghẽn băng thông Backend.

### Bước 4: Cung cấp tài liệu nhạy cảm qua Presigned GET URL
  - Khi người dùng yêu cầu xem/tải tệp riêng tư, Backend kiểm tra quyền sở hữu (Authorization) trong DB trước.
  - Nếu hợp lệ, sinh Presigned GET URL có thời hạn ngắn (ví dụ 300 giây) và đặt ResponseContentDisposition nếu muốn ép tải về.

### Bước 5: Thiết lập Lifecycle Rules dọn rác và chống lạm dụng
  - Bật Lifecycle Rule tự động xóa các phần tải lên dở dang (AbortIncompleteMultipartUpload sau 1-7 ngày) và chuyển tệp tạm sang xóa tự động.
  - Kiểm tra tệp sau khi upload (kích thước, magic bytes nếu là ảnh/PDF) trước khi xác nhận lưu đường dẫn vào Database.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Quy tắc Tách Bucket: Không bao giờ để chung tệp nhạy cảm (CCCD, hóa đơn) trong cùng bucket đang bật Public CDN.
- Quy tắc Kiểm tra trước khi ký: Backend phải xác thực quyền sở hữu tài nguyên TRƯỚC khi gọi hàm sinh Presigned GET URL.
- Không dựa vào mỗi phần mở rộng tên file (.jpg, .pdf) từ client; luôn giới hạn Content-Length và xác thực định dạng thực tế.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Để quyền Public Read cho toàn bộ bucket hoặc đặt đường dẫn file đoán được (như /invoices/1001.pdf) khiến ai cũng tải được tài liệu của người khác.
- [!] Cho phép Frontend upload file lên R2/S3 không giới hạn dung lượng trong Presigned Policy khiến người dùng đẩy file hàng GB làm tốn chi phí.
- [!] Quên cấu hình CORS trên bucket dẫn đến lỗi trình duyệt chặn khi gọi Presigned PUT URL.

### Checklist đầu ra bắt buộc
- [ ] Hai bucket tách biệt (Public CDN và Private) với IAM/Token giới hạn đúng phạm vi.
- [ ] Cấu hình CORS chỉ cho phép đúng tên miền Frontend của hệ thống.
- [ ] API sinh Presigned PUT/GET URL có kiểm tra phân quyền và giới hạn thời gian/dung lượng.
- [ ] Lifecycle Rule tự động dọn Multipart Upload bị treo.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/ops-s3-r2-object-storage-cdn.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\ops-s3-r2-object-storage-cdn` (Windows) hoặc `~/.gemini/config/plugins/ops-s3-r2-object-storage-cdn` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/ops-s3-r2-object-storage-cdn/` vào `.agents/skills/ops-s3-r2-object-storage-cdn` hoặc `.claude/skills/ops-s3-r2-object-storage-cdn`.

### Cấu trúc tệp trong Repository
```text
ops-s3-r2-object-storage-cdn/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/ops-s3-r2-object-storage-cdn/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
