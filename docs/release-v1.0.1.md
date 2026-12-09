# v1.0.1 릴리스 노트

코드·판정 기준 변경 없음(v1.0.0과 같은 동작).

## 변경 내용

- 채점 피드백을 반영해 팀원별 기여, 국내 현황의 출처, 평가 라벨의 한계와 README 구조를 보완하고 시험 재현 보고서 생성기를 추가했습니다. [#29](https://github.com/KYU-SW/AI-Addict/pull/29) · [#30](https://github.com/KYU-SW/AI-Addict/pull/30) · [#32](https://github.com/KYU-SW/AI-Addict/pull/32)
- 산출물 검토·승인 표에 팀 검토 결과를 반영했습니다. [#28](https://github.com/KYU-SW/AI-Addict/pull/28)
- README에서 기존 발표 자료를 찾을 수 있도록 링크를 추가했습니다. [#31](https://github.com/KYU-SW/AI-Addict/pull/31) · [v1.0.0 첨부파일](https://github.com/KYU-SW/AI-Addict/releases/tag/v1.0.0)
- 시연 구간의 블라인드 판독에 필요한 도구와 테스트를 추가했습니다. [#33](https://github.com/KYU-SW/AI-Addict/pull/33)
- 15주차 DOCX를 회의록 디렉터리로 옮기고, 개발 기록으로 재구성한 초안이며 실제 회의록이 아님을 표시했습니다. [#34](https://github.com/KYU-SW/AI-Addict/pull/34) · [#35](https://github.com/KYU-SW/AI-Addict/pull/35)
- 병합된 main에서 자동 생성한 시험 재현 보고서를 갱신했습니다. [#37](https://github.com/KYU-SW/AI-Addict/pull/37)

## 검증

| 검사 | 실행 결과 |
|---|---|
| pytest | 82개 통과, 경고 1개 |
| ruff | 통과 |
| 시연 벤치마크 재현 검사 | 저장된 결과와 일치 |

[자동 생성 시험 재현 보고서](../results/test-report.md)
