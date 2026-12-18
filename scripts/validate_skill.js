#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
  "id": "442",
  "slug": "ops-s3-r2-object-storage-cdn",
  "title": "Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN",
  "description": "Chuyển đổi lưu trữ tệp tin (ảnh, video, tài liệu, hóa đơn) từ ổ đĩa cục bộ VPS sang Object Storage chuẩn S3 hoặc Cloudflare R2: phân tách Public Bucket (qua CDN) và Private Bucket (truy cập bằng Presigned URL ngắn hạn), cấu hình CORS và chính sách bảo mật.",
  "category": "Hạ tầng Cloud, VPS, DevOps & SecOps",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Nhà cung cấp Object Storage",
      "detail": "Cloudflare R2, AWS S3, DigitalOcean Spaces hoặc MinIO self-hosted."
    },
    {
      "field": "Phân loại tệp công khai và riêng tư",
      "detail": "Nhóm tệp công khai (avatar, ảnh sản phẩm) và nhóm tệp riêng tư (hợp đồng, chứng từ, bài học trả phí)."
    },
    {
      "field": "Giới hạn upload từ trình duyệt",
      "detail": "Định dạng MIME cho phép, dung lượng tối đa và danh sách domain Frontend cần cấu hình CORS."
    },
    {
      "field": "Thời hạn hiệu lực Signed URL",
      "detail": "Ví dụ 60-300 giây cho upload và 5-15 phút cho tải xuống tài liệu nhạy cảm."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Tạo hai Bucket tách biệt (Public Assets và Private Docs)",
      "actions": [
        "Tạo bucket công khai (ví dụ media-public) gắn Custom Domain qua Cloudflare CDN để tận dụng cache toàn cầu và bật Block listing.",
        "Tạo bucket riêng tư (ví dụ docs-private) với thiết lập Block All Public Access tuyệt đối; không gắn domain công khai trực tiếp."
      ]
    },
    {
      "stepTitle": "Tạo Access Key theo nguyên tắc tối thiểu đặc quyền",
      "actions": [
        "Tạo API Token / IAM User chỉ có quyền đọc/ghi (s3:GetObject, s3:PutObject, s3:DeleteObject) đúng trên 2 bucket của ứng dụng, không dùng Root Key.",
        "Lưu Access Key ID và Secret Access Key vào Secret Manager / biến môi trường server, tuyệt đối không đưa xuống Frontend."
      ]
    },
    {
      "stepTitle": "Cấu hình CORS và quy trình Direct Upload qua Presigned PUT URL",
      "actions": [
        "Cấu hình CORS trên bucket chỉ cho phép các Origin hợp lệ (https://app.example.com) với phương thức PUT/GET cần thiết.",
        "Backend tạo Presigned PUT URL (giới hạn Content-Type, Content-Length tối đa và thời hạn 120 giây) để trình duyệt tải thẳng lên S3/R2 mà không làm nghẽn băng thông Backend."
      ]
    },
    {
      "stepTitle": "Cung cấp tài liệu nhạy cảm qua Presigned GET URL",
      "actions": [
        "Khi người dùng yêu cầu xem/tải tệp riêng tư, Backend kiểm tra quyền sở hữu (Authorization) trong DB trước.",
        "Nếu hợp lệ, sinh Presigned GET URL có thời hạn ngắn (ví dụ 300 giây) và đặt ResponseContentDisposition nếu muốn ép tải về."
      ]
    },
    {
      "stepTitle": "Thiết lập Lifecycle Rules dọn rác và chống lạm dụng",
      "actions": [
        "Bật Lifecycle Rule tự động xóa các phần tải lên dở dang (AbortIncompleteMultipartUpload sau 1-7 ngày) và chuyển tệp tạm sang xóa tự động.",
        "Kiểm tra tệp sau khi upload (kích thước, magic bytes nếu là ảnh/PDF) trước khi xác nhận lưu đường dẫn vào Database."
      ]
    }
  ],
  "rules": [
    "Quy tắc Tách Bucket: Không bao giờ để chung tệp nhạy cảm (CCCD, hóa đơn) trong cùng bucket đang bật Public CDN.",
    "Quy tắc Kiểm tra trước khi ký: Backend phải xác thực quyền sở hữu tài nguyên TRƯỚC khi gọi hàm sinh Presigned GET URL.",
    "Không dựa vào mỗi phần mở rộng tên file (.jpg, .pdf) từ client; luôn giới hạn Content-Length và xác thực định dạng thực tế."
  ],
  "pitfalls": [
    "Để quyền Public Read cho toàn bộ bucket hoặc đặt đường dẫn file đoán được (như /invoices/1001.pdf) khiến ai cũng tải được tài liệu của người khác.",
    "Cho phép Frontend upload file lên R2/S3 không giới hạn dung lượng trong Presigned Policy khiến người dùng đẩy file hàng GB làm tốn chi phí.",
    "Quên cấu hình CORS trên bucket dẫn đến lỗi trình duyệt chặn khi gọi Presigned PUT URL."
  ],
  "checklist": [
    "Hai bucket tách biệt (Public CDN và Private) với IAM/Token giới hạn đúng phạm vi.",
    "Cấu hình CORS chỉ cho phép đúng tên miền Frontend của hệ thống.",
    "API sinh Presigned PUT/GET URL có kiểm tra phân quyền và giới hạn thời gian/dung lượng.",
    "Lifecycle Rule tự động dọn Multipart Upload bị treo."
  ]
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
