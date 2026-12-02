# 기여 안내 (CONTRIBUTING)

이 저장소에서 코드·문서·데이터를 바꾸는 방법입니다. 팀이 정한 [`05 형상관리 계획서`](docs/deliverables/05-configuration-management.md)의 절차를 실제 GitHub 작업 단위로 옮겼습니다.

## 1. 역할

| 역할 | 담당 | 이 저장소에서 하는 일 | 형상관리 계획서의 역할 |
|---|---|---|---|
| PM | [김민혁](https://github.com/rlaalsgur187) | 일정·이슈·마일스톤 관리, 회의록, 기준선·릴리스 승인 | 팀 리드 |
| QA | [류광민](https://github.com/ssy9884-ux) | 데이터·재생기 검증, 평가(`evaluation/`, `results/`) 결과 확인, 회귀 결과 첨부 | 검증 담당 |
| CM | [이준용](https://github.com/leejunyong06) | 브랜치·태그·릴리스, `CHANGELOG.md`, 산출물 문서 버전 관리 | 형상 담당 |
| ENG | [이민준](https://github.com/MANBI049) | 에이전트·화면·서버 코드, CI 유지 | 기능 담당 |

경로별 기본 리뷰어는 [`.github/CODEOWNERS`](.github/CODEOWNERS)에 있습니다.

## 2. 브랜치

- `main`은 시연·배포 기준선입니다. **`main`에 직접 push하지 않습니다.** (`main`에 병합되면 Render가 자동 재배포합니다.)
- 저장소 설정의 `main` 보호 규칙: PR로만 병합, 승인 1명 이상, CI(`tests` / `test`) 통과 필수.
- 작업은 항상 새 브랜치에서 합니다. 이름은 `종류/짧은-설명`:

| 접두어 | 용도 | 예시 |
|---|---|---|
| `feature/` (또는 `feat/`) | 새 기능 | `feat/evaluation-ci` |
| `fix/` | 버그 수정 | `fix/bis-timer-reset` |
| `docs/` | 문서만 | `docs/readme-v1` |
| `test/`, `ci/`, `chore/` | 테스트, CI, 정리 | `chore/consistency` |

- 이미 공유된 커밋은 고치지 않습니다 (`rebase`·`amend`·`force push` 금지). 잘못된 커밋은 되돌리는 커밋(`git revert`)으로 바로잡습니다.

## 3. 커밋 메시지

```
type(scope): 한국어 요약 (50자 안팎)

필요하면 빈 줄 뒤에 이유와 영향을 적습니다.
```

| type | 뜻 |
|---|---|
| `feat` | 기능 추가 |
| `fix` | 버그 수정 (화면 문구 오류 포함) |
| `docs` | 문서 |
| `test` | 테스트 |
| `ci` | GitHub Actions 등 |
| `chore` | 설정·정리 (동작 변화 없음) |
| `refactor` | 동작은 그대로 두고 코드 구조만 변경 |

`scope`는 바뀐 곳입니다: `agents`, `core`, `ui`, `config`, `eval`, `readme`, `decisions`, `repo` 등.
예: `fix(ui): TCI 농도 칸을 기록 농도와 승인된 목표 두 줄로 분리`, `feat(eval): 시연 데이터 벤치마크 추가`.

한 커밋에는 한 가지 변경만 넣습니다. 커밋마다 테스트가 통과하는 상태를 유지합니다.

## 4. 이슈 → PR → 리뷰 → 병합

1. **이슈 만들기**: [버그](.github/ISSUE_TEMPLATE/bug.md) 또는 [기능·변경 요청](.github/ISSUE_TEMPLATE/feature.md) 양식으로. 담당자와 마일스톤을 지정합니다.
2. **브랜치에서 작업**하고 작은 커밋으로 나눕니다.
3. **PR 열기**: [PR 양식](.github/PULL_REQUEST_TEMPLATE.md)의 변경 대상·이유·파급 영향·검증 방법·복구 계획을 채우고, 본문에 `Closes #이슈번호`를 적습니다.
4. **CI 통과**: GitHub Actions(`tests`)가 초록색이어야 합니다.
5. **리뷰 1명 이상 승인** 후 병합합니다. 판단 기준(`config.py`, `agents/`)을 바꾼 PR은 ENG와 QA가 모두 확인합니다.
6. 병합 후 브랜치는 지워도 됩니다.

## 5. 테스트 통과 조건

PR을 열기 전에 저장소 최상위에서 아래가 모두 통과해야 합니다. CI도 같은 순서로 돌립니다.

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest                                      # 단위 테스트 + 기존 검증 스크립트 5개
python evaluation/run_demo_benchmark.py --check   # 시연 벤치마크가 저장된 결과와 같은지
```

변경 종류에 따라 더 확인할 것 (형상관리 계획서의 '변경 유형별 회귀 범위'를 지금 테스트로 옮긴 것):

| 바꾼 것 | 추가로 할 일 |
|---|---|
| 경보 기준·지속시간·점수 (`config.py`, `agents/`) | `docs/DECISIONS.md`의 D-09에 **'변경'** 표시로 새 결정 추가(옛 결정은 지우지 않음), `python test_demo_clips.py`로 D-07 시연 타임라인 확인, `python evaluation/run_demo_benchmark.py`로 `results/` 다시 저장, 홀드아웃(`python evaluation/run_holdout.py --offline`) 다시 실행 |
| 케이스·시작 위치 (`data/selected_cases.csv`, `demo/`) | `python test_real_replayer.py`, `python test_demo_clips.py`, D-07 표 갱신 |
| 화면 (`static/`) | 로컬에서 `python main.py`로 중앙·상세·억제 내역·통계 창을 직접 확인, 스크린샷이 달라지면 `docs/images/` 갱신 |
| 문서만 | 링크가 깨지지 않았는지 확인 |

평가 결과(`results/`)는 실제 실행 출력만 커밋합니다. 결과가 나빠도 기준·라벨을 고쳐 맞추지 않습니다.

## 6. 데이터와 비밀값

- `cases/`(수술 전체 기록), `eval_cache/`(홀드아웃 다운로드), `.env`는 커밋하지 않습니다. `.gitignore`에 이미 들어 있습니다.
- 저장소에 들어가는 데이터는 `demo/`의 시연 구간(VitalDB 공개 데이터, 약 4MB)뿐입니다.
- 배포 관리자 키(`ADMIN_KEY`)는 Render 환경변수에만 둡니다.

## 7. 결정 기록과 회의록

- 기준·구성·범위를 정하거나 바꾸면 [`docs/DECISIONS.md`](docs/DECISIONS.md)에 날짜와 이유를 남깁니다. 바뀐 결정은 지우지 않고 "변경" 표시 후 새 결정을 덧붙입니다.
- 회의는 [`docs/meetings/TEMPLATE.md`](docs/meetings/TEMPLATE.md)를 복사해 `docs/meetings/YYYY-MM-DD.md`로 남깁니다.

## 8. 릴리스 (CM)

1. PM이 기준선으로 삼을 `main` 커밋을 승인합니다.
2. CM이 `CHANGELOG.md`에 버전 항목을 정리하고 릴리스 노트(`docs/release-vX.Y.Z.md`)를 준비합니다.
3. 승인된 커밋에 태그를 만들고 GitHub 릴리스를 올립니다.
   ```bash
   git checkout main && git pull
   git tag -a v1.0.0 -m "v1.0.0 시연 기준선"
   git push origin v1.0.0
   gh release create v1.0.0 --title "v1.0.0 시연 기준선" --notes-file docs/release-v1.0.0.md
   ```
4. 문제가 생기면 마지막 승인 태그로 되돌려 재생 시험(`pytest`)을 다시 돌립니다.
