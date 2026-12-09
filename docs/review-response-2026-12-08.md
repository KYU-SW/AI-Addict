# 2026-12-08 AI 채점 지적 대응표

- 채점: 2026-12-08 교수님 AI 채점기, 기준 커밋 [`bfea955`](https://github.com/KYU-SW/AI-Addict/commit/bfea955), 93/100
- 대응 PR: [#29](https://github.com/KYU-SW/AI-Addict/pull/29) 팀원별 기여(A) → [#30](https://github.com/KYU-SW/AI-Addict/pull/30) 문서 보강(B) → [#32](https://github.com/KYU-SW/AI-Addict/pull/32) 시험 재현 보고서(C). 세 PR 모두 코드(`config.py`, `agents/`, `core/`, `main.py`, `static/`, `data/`, `replay/`)와 `results/`의 기존 수치를 바꾸지 않습니다.
- 해결하지 못한 것은 '남은 한계'에 그대로 적었습니다.

| 항목 (점수) | 지적 | 대응 | 파일·PR | 남은 한계 |
|---|---|---|---|---|
| 1. 배경 (9/10) | 사용 인력 부담의 정량 출처는 현장·국가별 맥락을 더 좁혀 제시하면 좋다 | README '왜 필요한가' 1절을 **국내 현황**과 **해외 연구 근거**로 나눔. 국내 현황에 심평원 3차 마취 적정성 평가(2023년 1\~3월 진료분)의 전문의 1인당 월평균 마취시간(전체 153.4시간, 상급종합 178.6·종합병원 127.4·전문병원 203.5)과 2개 이상 기관 동시 근무 전문의 369명(2026년 3월 말, YTN 보도·서미화 의원실 자료)을 원문 확인 후 추가. '여러 병원을 오가는 근무'와 '한 병원 안 여러 방 동시 담당'이 다르다는 점, 미국 자료(Burns 2022)는 국내에 그대로 옮길 수 없다는 점을 명시. 30초 요약 '문제' 칸에 국내 수치 한 줄. 참고문헌 11·12를 완전한 서지로, 13을 기사별(13·19·20)로 나눔 | [`README.md`](../README.md#why), [참고문헌](../README.md#references), [`docs/DECISIONS.md`](DECISIONS.md) D-13, PR #30 | '한 병원 안에서 전문의 1명이 동시에 맡는 방 수'에 대한 국내 공식 통계는 찾지 못함. 보건복지부(2024.8)·중앙일보(2024.8) 원문 링크는 다시 찾지 못해 '원문 제목·링크 미확보'로 표시 |
| 3. 근거 (9/10) | 라벨은 케이스당 사건 하나여서 '라벨 외 경보'가 모두 오경보는 아니다. 임상 사건 라벨과 현장 경보 부담은 독립 검증이 필요하다 | README 홀드아웃 절에 **D-06 라벨 vs 시스템 노랑 조건** 비교 표 추가. 탐지율은 규칙 동작 확인이지 임상 민감도가 아니며, 의미 있는 지표는 지연 시간과 라벨 외 경보라고 명시. 라벨 외 경보를 전문의 1명(4개 방 동시 운영 가정) 기준으로 환산: 7.21 × 4 = 시간당 28.84건 (원시 기준 64.04 × 4 = 256.16건), 가정과 한계를 함께 적음. 한계 표에 '라벨 한계' 행, Roadmap에 독립 검증 절차(판독자 2명 블라인드 판독 → 불일치 전문의 확정·κ 보고 → 재계산 → 의료진 우선순위 검토) | [라벨과 경보 조건의 차이](../README.md#label-limits), [현장 경보 부담](../README.md#alarm-burden), [한계](../README.md#limitations), [Roadmap](../README.md#roadmap), PR #30 | **독립 검증은 하지 않았음** (절차만 적음). 4개 방 환산값은 방당 평균을 4배 한 값이며 실제 동시 재생 측정이 아님 |
| 4. 차별성 (19/20) | 개인 역할표의 형상관리 산출물/PR 기여를 별도 연결하면 포트폴리오 설득력이 더 커진다. 팀원별 역할과 대표 커밋을 명시하자 | README '팀원 및 역할' 아래에 **팀원별 기여 표**(이름·GitHub·역할·한 일·커밋/PR 근거 링크)와 **AI 도구(Claude Code)로 작성한 PR 표**(PR별 실제 커밋 요약) 추가. PM 활동 기록 `docs/activities.md` 추가. 기말 발표 시연 영상은 v1.0.0 릴리스에 첨부하고 링크(PR #32). 모든 SHA는 `git cat-file`로 존재 확인 | [팀원별 기여](../README.md#contributions-by-member), [AI 도구로 작성한 PR](../README.md#ai-prs), [`docs/activities.md`](activities.md), PR #29 | 발표·시연 운영·회의 기록은 저장소에 근거 자료(파일·링크)가 아직 없어 넣지 않음 |
| 5. 완성도 (37/40) | 로컬 Python에는 pytest가 없어 시험을 재실행하지 못했다. 홀드아웃은 인터넷·VitalDB 원자료가 필요하며 독립 임상 검증을 대체하지 않는다 | `evaluation/make_test_report.py`가 `pytest --cov`, `ruff check .`, `run_demo_benchmark.py --check`를 실행해 **`results/test-report.md`**(측정 커밋·시각·OS·Python·패키지 버전·명령·통과/실패 수·파일별 커버리지·ruff·벤치마크 재현)를 만듦. Python 3.13으로 실행한 결과를 커밋. README에 '빠른 시작'(설치·실행·테스트 각 1줄)과 보고서 링크 | [`results/test-report.md`](../results/test-report.md), [`evaluation/make_test_report.py`](../evaluation/make_test_report.py), [빠른 시작](../README.md#quickstart), PR #32 | 홀드아웃 재실행에는 여전히 인터넷·VitalDB 다운로드가 필요함 (CI 제외). 홀드아웃은 독립 임상 검증을 대체하지 않음 (위 3번 참고) |

## README 구조 정리 (내용 삭제 없음, 순서만 옮김)
- 30초 요약 바로 아래에 '빠른 시작'과 이 대응표 링크
- 한계 표의 '향후 과제'를 Roadmap 체크리스트로 옮김 (표는 그대로 둠)
- 큰 섹션 끝마다 '맨 위로' 링크, Acknowledgments 추가, 목차 갱신
- 참고 구성: [othneildrew/Best-README-Template](https://github.com/othneildrew/Best-README-Template)

## 확인 방법
- README의 수치는 `results/benchmark.md`·`results/holdout.md`(`.json`)와 대조했고, 상대 경로 링크가 실제 파일을 가리키는지 스크립트로 확인했습니다.
- 출처는 원문을 직접 열어 확인한 것만 넣었습니다. 확인 기록은 [`docs/DECISIONS.md`](DECISIONS.md) D-13에 있습니다.
