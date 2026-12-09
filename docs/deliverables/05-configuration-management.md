# 05 형상관리 계획서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/05 형상관리 계획서.hwp`](../../Deliverable/05%20형상관리%20계획서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.  
> 구현 착수 전에 쓴 이전 판(v0.2)은 v1.0.0 태그에 남아 있습니다: [원본 hwp](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/Deliverable/05%20형상관리%20계획서.hwp) · [그때의 요약본](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/docs/deliverables/05-configuration-management.md)

## 1. 형상 식별과 기준선

| 형상 항목 | 위치 |
|---|---|
| 소스 | `agents/`, `core/`, `main.py`, `static/` |
| 데이터 | `demo/`, `data/selected_cases.csv` |
| 설정 | `config.py` |
| 문서 | `Deliverable/`, `docs/`, `results/` |

- 기준선: **2026-12-02 v1.0.0** (시연 기준선). 원본 HWP와 개정 문서를 구분한다.

## 2. 변경 통제 절차

이슈 등록(목적·영향 범위) → 별도 브랜치 → 커밋 → PR(관련 요구사항과 시험 증적 첨부) → CI 통과 → 리뷰 1명 이상 승인 → `main` 병합. `main` 직접 push는 하지 않는다 ([`CONTRIBUTING.md`](../../CONTRIBUTING.md)).

## 3. 릴리스와 복구 관리

- 변경 이유는 [`CHANGELOG.md`](../../CHANGELOG.md)와 [`docs/DECISIONS.md`](../DECISIONS.md)에 적고, 릴리스 태그로 재현 가능한 기준을 유지한다.
- 비밀값과 `cases/` 원본 자료는 공개 산출물과 분리한다.
- 후속 보완: 데이터별 해시 매니페스트, 공식 인수 승인 기록.
- 원본 문장: "기존 HWP 원본을 보존하고 본 개정판을 별도로 관리한다."

## 저장소와 대조 (2026-12-03)

- 태그 `v1.0.0`과 GitHub 릴리스 "v1.0.0 시연 기준선"이 있고, `main`에는 보호 규칙(PR 필수, 승인 1명, `test` 통과 필수)이 걸려 있습니다.
- **원본 보존 방식이 원본 문장과 다릅니다.** 개정판 01\~10은 같은 파일 이름으로 `Deliverable/`의 기존 hwp를 교체했습니다(2026-12-03). 이전 판(v0.2)은 v1.0.0 태그와 git 기록에 그대로 남아 있으므로 '보존'은 되어 있지만, 다른 이름·폴더로 '별도 관리'하지는 않습니다. 이전 판 위치는 각 요약본 머리말에 링크했습니다.
- 데이터 해시 매니페스트는 아직 없습니다 (원본도 후속 과제로 적음).
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
