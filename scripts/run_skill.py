#!/usr/bin/env python3
"""Python runner and input validator for ops-s3-r2-object-storage-cdn."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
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
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
