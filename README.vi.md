# Quality-app-skill (Tiếng Việt)

[![CI](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/ldo11/Quality-app-skill)](https://github.com/ldo11/Quality-app-skill/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+ stdlib](https://img.shields.io/badge/Python-3.10%2B%20stdlib-3776ab.svg)](tools/quality.py)
[![Skills: 10](https://img.shields.io/badge/Skills-10%20agent--agnostic-1a7f37.svg)](#bản-đồ-bộ-skill-10-skill)

[English](README.md) | **Tiếng Việt**

Bộ skill QA độc lập với agent (v1.1) giúp AI coding agent nâng cao chất lượng sản phẩm từ đầu đến cuối — từ quản lý yêu cầu, thiết kế test theo chuẩn ISTQB, review thiết kế, **quét lỗ hổng bảo mật trong code**, tự động hóa test gắn thẻ, **kiểm thử hiệu năng/tải (k6/JMeter)**, **phát hiện & xử lý flaky test**, ma trận truy vết HTML offline, đến cổng chất lượng CI/CD.

Chỉ cần nói một câu sau khi cài đặt:

> **"Apply Quality-app-skill to this repo."**

---

## Luồng tổng thể (v1.1)

```mermaid
flowchart LR
  R["1. Requirements<br/>(REQ-### + NFRs)"] --> T["2. ISTQB Test Design<br/>(TC-### JSON)"]
  R --> D["3. Design Review &<br/>Security Scan"]
  T --> A["4. Automation · Perf (k6/JMeter)<br/>· Flaky Detection"]
  D --> A
  A --> X["JUnit · SARIF<br/>k6 JSON · JTL CSV"]
  X --> M["5. HTML Matrix<br/>(không CDN, deterministic)"]
  M --> G["6. CI/CD Gates<br/>(Quality · Sec · CodeQL · Perf · Flaky)"]
```

Công cụ `tools/quality.py` chỉ dùng thư viện chuẩn Python 3 — không cần cài package bên ngoài.

---

## Bản đồ bộ skill (10 skill)

| Skill | Mục tiêu | Đầu ra chính |
|---|---|---|
| [`quality-app`](skills/quality-app/SKILL.md) | **Orchestrator** điều phối 9 năng lực qua 6 giai đoạn | Bộ `quality/` + CI |
| [`requirement-management`](skills/requirement-management/SKILL.md) | `REQ-###` bất biến, vòng đời, MoSCoW, GWT, NFR bảo mật/hiệu năng | `quality/requirements.json` |
| [`istqb-test-design`](skills/istqb-test-design/SKILL.md) | `TC-###` theo rủi ro với 8 kỹ thuật kiểm thử* | `quality/test-cases.json` |
| [`software-design-review`](skills/software-design-review/SKILL.md) | Review **chỉ đọc** 4 checklist (UI/UX, DB, Security, Integration) | `quality/design-review-report.md` |
| [`security-code-scanning`](skills/security-code-scanning/SKILL.md) | STRIDE, Semgrep, CodeQL, SCA, gitleaks, Trivy, ZAP baseline, audit thủ công** | `quality/security-findings.json` |
| [`automation-test-implementation`](skills/automation-test-implementation/SKILL.md) | Phát hiện stack + Playwright TS, Pytest, JUnit 5 | Test gắn thẻ `[REQ-###][TC-###]` |
| [`performance-load-testing`](skills/performance-load-testing/SKILL.md) | Mô hình tải, mẫu k6 + JMeter, % hồi quy, playbook chẩn đoán bottleneck | `quality/perf-results.json` |
| [`flaky-test-management`](skills/flaky-test-management/SKILL.md) | Phát hiện flip-rate từ lịch sử JUnit, phân loại 8 nhóm, cách ly có thời hạn*** | `quality/flaky-report.json` |
| [`traceability-matrix`](skills/traceability-matrix/SKILL.md) | 1 file HTML offline (REQ/TC + Security + Perf + Flaky) | `quality/traceability-matrix.html` |
| [`ci-cd-test-execution`](skills/ci-cd-test-execution/SKILL.md) | 6 template CI: Quality (GHA/Azure), Security, CodeQL, Perf, Flaky | `.github/workflows/*.yml` |

*\*Diễn đạt gốc theo kỹ thuật kiểm thử phổ biến; không sao chép giáo trình ISTQB hay tuyên bố chứng nhận.*
*\*\*Giới hạn trung thực: quét bảo mật giảm rủi ro, không đảm bảo phát hiện mọi lỗ hổng.*
*\*\*\*Giới hạn trung thực: phát hiện flaky cần nhiều lần chạy lặp lại; một lần xanh không chứng minh điều gì.*

---

## Cài đặt

```bash
git clone https://github.com/ldo11/Quality-app-skill.git
cd Quality-app-skill

python3 tools/install.py --target agents
python3 tools/install.py --target claude
python3 tools/install.py --target all
python3 tools/install.py --dest /duong-dan/.agents/skills --check
```

**Windows (PowerShell):** `.\tools\install.ps1 -Target agents`

---

## Bắt đầu nhanh trong 5 phút (v1.1)

```bash
python3 tools/quality.py validate examples/demo-app/quality
python3 tools/quality.py validate tests/fixtures/v11_valid
python3 tools/quality.py gates tests/fixtures/v11_valid
python3 tools/quality.py flaky examples/demo-app/quality/flaky-history --quality-dir examples/demo-app/quality
python3 tools/quality.py matrix examples/demo-app/quality --out /tmp/demo-matrix.html
diff -u examples/demo-app/quality/traceability-matrix.html /tmp/demo-matrix.html
python3 -m unittest discover -s tests -v
```

---

## Tài liệu chi tiết

- [Hướng dẫn quét bảo mật](docs/SECURITY_SCANNING_GUIDE.md)
- [Hướng dẫn kiểm thử hiệu năng/tải](docs/PERFORMANCE_TESTING_GUIDE.md)
- [Hướng dẫn phát hiện & xử lý flaky test](docs/FLAKY_TEST_GUIDE.md)
- [Quy trình tổng thể](docs/WORKFLOW_GUIDE.md) · [Áp dụng vào repo có sẵn](docs/ADOPT_EXISTING_REPO.md)
- [Quality Gates](docs/QUALITY_GATES_GUIDE.md) · [Mẫu prompt copy-paste](docs/PROMPT_EXAMPLES.md)
- [FAQ](docs/FAQ.md) · [Glossary](docs/GLOSSARY.md) · [Kế hoạch v1.1](docs/PLAN_V1_1.md)
- [Đóng góp](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Giấy phép

MIT © 2026 [ldo11](LICENSE)
