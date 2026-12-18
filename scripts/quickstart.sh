#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="442"
SKILL_SLUG="ops-s3-r2-object-storage-cdn"
REPO_URL="https://github.com/vbc-official/ops-s3-r2-object-storage-cdn.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Nhà cung cấp Object Storage" "Cloudflare R2, AWS S3, DigitalOcean Spaces hoặc MinIO self-hosted."
  printf '  - %s: %s\n' "Phân loại tệp công khai và riêng tư" "Nhóm tệp công khai (avatar, ảnh sản phẩm) và nhóm tệp riêng tư (hợp đồng, chứng từ, bài học trả phí)."
  printf '  - %s: %s\n' "Giới hạn upload từ trình duyệt" "Định dạng MIME cho phép, dung lượng tối đa và danh sách domain Frontend cần cấu hình CORS."
  printf '  - %s: %s\n' "Thời hạn hiệu lực Signed URL" "Ví dụ 60-300 giây cho upload và 5-15 phút cho tải xuống tài liệu nhạy cảm."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Hai bucket tách biệt (Public CDN và Private) với IAM/Token giới hạn đúng phạm vi."
  printf '%s\n' "2. [ ] Cấu hình CORS chỉ cho phép đúng tên miền Frontend của hệ thống."
  printf '%s\n' "3. [ ] API sinh Presigned PUT/GET URL có kiểm tra phân quyền và giới hạn thời gian/dung lượng."
  printf '%s\n' "4. [ ] Lifecycle Rule tự động dọn Multipart Upload bị treo."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
