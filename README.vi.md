# Quality-app-skill (Tiếng Việt)

[![CI](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+ stdlib](https://img.shields.io/badge/Python-3.10%2B%20stdlib-3776ab.svg)](tools/quality.py)
[![Skills: 7](https://img.shields.io/badge/Skills-7%20agent--agnostic-1a7f37.svg)](#bản-đồ-bộ-skill)

[English](README.md) | **Tiếng Việt**

Bộ skill QA độc lập với agent (agent-agnostic) giúp AI coding agent nâng cao chất lượng sản phẩm từ đầu đến cuối — từ quản lý yêu cầu, thiết kế test theo kỹ thuật chuẩn ISTQB, review thiết kế read-only, tự động hóa test gắn thẻ truy vết, tạo ma trận truy vết HTML độc lập, đến cổng chất lượng (quality gates) trong CI/CD.

Sau khi cài đặt, chỉ cần một câu với agent:

> **"Apply Quality-app-skill to this repo."**

---

## Luồng làm việc tổng thể (1 → 6)

```mermaid
flowchart LR
  R["1. Requirements<br/>(REQ-### JSON)"] --> T["2. ISTQB Test Design<br/>(TC-### JSON)"]
  R --> D["3. Design Review<br/>(UI/UX · DB · Sec · Int)"]
  T --> A["4. Test Automation<br/>(Playwright · Pytest · JUnit)"]
  D --> A
  A --> X["JUnit XML / JSON<br/>results/"]
  X --> M["5. HTML Matrix<br/>(không CDN, deterministic)"]
  M --> G["6. CI/CD Gates<br/>(Actions · Azure)"]
```

Mỗi bước được kiểm soát bằng JSON Schema chuẩn và `tools/quality.py` (chỉ dùng thư viện chuẩn Python 3 — không cần cài thêm package bên ngoài).

---

## Bản đồ bộ skill

| Skill | Mục tiêu | Đầu ra chính |
|---|---|---|
| [`quality-app`](skills/quality-app/SKILL.md) | **Orchestrator** điều phối bước 1–6 kèm cổng chất lượng | Bộ `quality/` + CI |
| [`requirement-management`](skills/requirement-management/SKILL.md) | Mã bất biến `REQ-###`, vòng đời, MoSCoW, GWT, NFR, version & tác động thay đổi | `quality/requirements.json` |
| [`istqb-test-design`](skills/istqb-test-design/SKILL.md) | Thiết kế `TC-###` theo rủi ro với 8 kỹ thuật kiểm thử* | `quality/test-cases.json` |
| [`software-design-review`](skills/software-design-review/SKILL.md) | Review **chỉ đọc** 4 checklist: UI/UX, DB, Security (OWASP), Integration | `quality/design-review-report.md` |
| [`automation-test-implementation`](skills/automation-test-implementation/SKILL.md) | Phát hiện stack + adapter Playwright TS, Pytest, JUnit 5 + cách ly test flaky | Test gắn thẻ `[REQ-###][TC-###]` |
| [`traceability-matrix`](skills/traceability-matrix/SKILL.md) | Xuất 1 file HTML offline hiển thị độ phủ, orphan, test cũ (stale) | `quality/traceability-matrix.html` |
| [`ci-cd-test-execution`](skills/ci-cd-test-execution/SKILL.md) | Template GitHub Actions & Azure Pipelines (PR gate, nightly, OIDC) | `.github/workflows/quality.yml` |

*\*Áp dụng các kỹ thuật thiết kế kiểm thử phổ biến bằng diễn đạt gốc; không sao chép giáo trình ISTQB có bản quyền và không tuyên bố chứng nhận.*

---

## Cài đặt

Clone repo rồi cài vào `.agents/skills/`, `.claude/skills/`, hoặc bất kỳ thư mục nào. Bộ cài tự động đóng gói `tools/quality.py`, `schemas/` và `templates/` vào `<dest>/quality-app/` để skill chạy độc lập trong repo đích.

```bash
git clone https://github.com/ldo11/Quality-app-skill.git
cd Quality-app-skill

# Mặc định: .agents/skills/
python3 tools/install.py --target agents

# Hoặc .claude/skills/
python3 tools/install.py --target claude

# Hoặc cả hai
python3 tools/install.py --target all

# Hoặc thư mục tùy chọn (mặc định không ghi đè nếu thiếu --force)
python3 tools/install.py --dest /duong-dan/toi/repo/.agents/skills

# Xem trước hoặc kiểm tra đồng bộ
python3 tools/install.py --dest /duong-dan/toi/repo/.agents/skills --dry-run
python3 tools/install.py --dest /duong-dan/toi/repo/.agents/skills --check
```

**Windows (PowerShell):**

```powershell
.\tools\install.ps1 -Target agents
.\tools\install.ps1 -Dest C:\path\to\your-repo\.agents\skills -Check
```

---

## Bắt đầu nhanh trong 5 phút

```bash
# 1. Kiểm tra dữ liệu demo (12 REQ, 25 TC, 0 orphan)
python3 tools/quality.py validate examples/demo-app/quality

# 2. Thử với fixture cố ý lỗi (trả về exit 1: orphan REQ, mã không tồn tại, result chưa gắn thẻ)
python3 tools/quality.py validate tests/fixtures/broken || true

# 3. Sinh lại ma trận truy vết HTML không CDN (kết quả giống hệt nhau từng byte)
python3 tools/quality.py matrix examples/demo-app/quality --out /tmp/demo-matrix.html
diff -u examples/demo-app/quality/traceability-matrix.html /tmp/demo-matrix.html

# 4. Kiểm tra quality gates trên fixture đạt (exit 0) và demo có lỗi mô phỏng (exit 2)
python3 tools/quality.py gates tests/fixtures/passing
python3 tools/quality.py gates examples/demo-app/quality || true

# 5. Chạy toàn bộ unit test
python3 -m unittest discover -s tests -v
```

Mở `examples/demo-app/quality/traceability-matrix.html` hoặc `quality/traceability-matrix.html` trực tiếp bằng trình duyệt — không cần server hay Internet.

---

## Demo & Dogfooding

- **Demo App** ([`examples/demo-app/quality/`](examples/demo-app/quality/)): 12 yêu cầu (11 active + 1 deprecated) và 25 test case minh họa đầy đủ trạng thái `pass`, `fail`, `blocked`, `not-run`, 1 test cách ly (`quarantined`), và 1 test cũ (`stale`). Không có orphan (`validate` exit `0`, `gates` exit `2`).
- **Tự áp dụng lên chính repo (Dogfooding)** ([`quality/`](quality/)): chạy unit test thật xuất JUnit XML (`quality/results/unittest-junit.xml`) và vượt qua toàn bộ 10 quality gates trong CI.
- **Ví dụ automation** ([`examples/automation/`](examples/automation/)): mẫu [Playwright TS](examples/automation/playwright/), [Pytest](examples/automation/pytest/), và [JUnit 5](examples/automation/junit/) gắn thẻ `[REQ-###][TC-###]`.

---

## Tài liệu chi tiết

- [Hướng dẫn quy trình 1–6](docs/WORKFLOW_GUIDE.md)
- [Áp dụng vào repo có sẵn](docs/ADOPT_EXISTING_REPO.md)
- [Hướng dẫn Quality Gates](docs/QUALITY_GATES_GUIDE.md)
- [Mẫu prompt copy-paste](docs/PROMPT_EXAMPLES.md)
- [Câu hỏi thường gặp (FAQ)](docs/FAQ.md)
- [Thuật ngữ (Glossary)](docs/GLOSSARY.md)
- [Kế hoạch triển khai](docs/PLAN.md)
- [Đóng góp](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

---

## Ngoài phạm vi v1 (Backlog)

- MCP server wrapper
- Template cho GitLab CI và Jenkins
- Adapter mobile-native (Appium, Espresso, XCUITest)
- Dashboard đa repo dạng hosted service

## Giấy phép

MIT © 2026 [ldo11](LICENSE)
