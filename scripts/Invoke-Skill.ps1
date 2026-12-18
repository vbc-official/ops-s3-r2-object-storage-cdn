<#
.SYNOPSIS
PowerShell runner for standalone skill repository ops-s3-r2-object-storage-cdn.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/ops-s3-r2-object-storage-cdn'
)

$ErrorActionPreference = 'Stop'
$SkillId = '442'
$SkillSlug = 'ops-s3-r2-object-storage-cdn'
$RepoUrl = 'https://github.com/vbc-official/ops-s3-r2-object-storage-cdn.git'

$RequiredInputs = @(
    @{ Field = 'Nhà cung cấp Object Storage'; Detail = 'Cloudflare R2, AWS S3, DigitalOcean Spaces hoặc MinIO self-hosted.' },
    @{ Field = 'Phân loại tệp công khai và riêng tư'; Detail = 'Nhóm tệp công khai (avatar, ảnh sản phẩm) và nhóm tệp riêng tư (hợp đồng, chứng từ, bài học trả phí).' },
    @{ Field = 'Giới hạn upload từ trình duyệt'; Detail = 'Định dạng MIME cho phép, dung lượng tối đa và danh sách domain Frontend cần cấu hình CORS.' },
    @{ Field = 'Thời hạn hiệu lực Signed URL'; Detail = 'Ví dụ 60-300 giây cho upload và 5-15 phút cho tải xuống tài liệu nhạy cảm.' }
)
$Checklist = @(
    'Hai bucket tách biệt (Public CDN và Private) với IAM/Token giới hạn đúng phạm vi.',
    'Cấu hình CORS chỉ cho phép đúng tên miền Frontend của hệ thống.',
    'API sinh Presigned PUT/GET URL có kiểm tra phân quyền và giới hạn thời gian/dung lượng.',
    'Lifecycle Rule tự động dọn Multipart Upload bị treo.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Thiết lập lưu trữ đối tượng S3 / Cloudflare R2 kèm Signed URL và CDN'
            Category = 'Hạ tầng Cloud, VPS, DevOps & SecOps'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
