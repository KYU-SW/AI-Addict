"""시험 재현 보고서 생성: pytest(커버리지)·ruff·시연 벤치마크 재현 확인을 실행해 results/test-report.md를 만든다.

사용 (저장소 최상위에서):
    python evaluation/make_test_report.py              → results/test-report.md 저장
    python evaluation/make_test_report.py --out PATH   → 다른 위치에 저장

- 세 명령은 CI(.github/workflows/tests.yml)와 같은 순서·옵션으로 실행한다.
- 커버리지 데이터·JUnit XML 같은 중간 파일은 임시 폴더에만 만들고 저장소에는 남기지 않는다.
- 하나라도 실패하면 보고서는 그대로 저장하고 종료 코드 1을 돌려준다 (실패도 결과로 남긴다).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shlex
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO / "results" / "test-report.md"
# 보고서에 버전을 적을 패키지 (requirements*.txt의 주요 항목)
PACKAGES = ("pytest", "pytest-cov", "coverage", "ruff", "fastapi", "uvicorn", "numpy", "pandas", "pyarrow", "scipy", "httpx")
STEP_TIMEOUT_S = 900   # 한 단계 최대 실행 시간 (CI timeout 20분보다 짧게)
TAIL_LINES = 15        # 보고서에 붙일 출력 끝부분 줄 수


@dataclass
class StepResult:
    name: str
    command: list[str]
    returncode: int
    output: str
    seconds: float

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    def tail(self, n: int = TAIL_LINES) -> str:
        # 임시 폴더 경로가 찍히는 줄은 컴퓨터마다 달라 보고서에서 뺀다
        lines = [ln.rstrip() for ln in self.output.strip().splitlines() if not ln.startswith("Coverage JSON written")]
        return "\n".join(lines[-n:])


def run_step(name: str, command: list[str], env: dict[str, str]) -> StepResult:
    """명령 하나를 저장소 최상위에서 실행하고 출력·종료 코드를 모은다. 시간 초과도 실패로 기록한다."""
    start = dt.datetime.now()
    try:
        proc = subprocess.run(command, cwd=REPO, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=STEP_TIMEOUT_S)
        code, out = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except FileNotFoundError as exc:
        code, out = 127, f"실행 파일을 찾지 못함: {exc}"
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", "replace")
        code, out = 124, f"{partial}\n시간 초과 ({STEP_TIMEOUT_S}초)"
    return StepResult(name, command, code, out, (dt.datetime.now() - start).total_seconds())


def git(*args: str) -> str:
    """git 명령 출력. git이 없거나 저장소가 아니면 빈 문자열."""
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30).stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def package_versions() -> list[tuple[str, str]]:
    out = []
    for name in PACKAGES:
        try:
            out.append((name, metadata.version(name)))
        except metadata.PackageNotFoundError:
            out.append((name, "설치 안 됨"))
    return out


def parse_junit(path: Path) -> dict[str, int] | None:
    """pytest JUnit XML에서 전체·실패·오류·건너뜀 수를 읽는다. 파일이 없거나 깨졌으면 None."""
    if not path.is_file():
        return None
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return None
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    total = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for suite in suites:
        for key in total:
            total[key] += int(suite.get(key, 0))
    total["passed"] = total["tests"] - total["failures"] - total["errors"] - total["skipped"]
    return total


def parse_coverage(path: Path) -> tuple[list[tuple[str, int, int, int, int, float]], dict] | None:
    """coverage JSON에서 파일별 (문장, 놓친 문장, 분기, 부분 분기, %)와 전체 합계를 읽는다."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    rows = []
    for fname, info in sorted(data.get("files", {}).items()):
        s = info.get("summary", {})
        rows.append((Path(fname).as_posix(), s.get("num_statements", 0), s.get("missing_lines", 0),
                     s.get("num_branches", 0), s.get("num_partial_branches", 0), s.get("percent_covered", 0.0)))
    return rows, data.get("totals", {})


def fmt_cmd(command: list[str]) -> str:
    """보고서용 명령 문자열. 실행 중인 파이썬 경로 대신 'python'으로 적어 컴퓨터마다 같게 보이게 한다."""
    shown = ["python" if c == sys.executable else c for c in command]
    return shlex.join(shown)


def render(steps: dict[str, StepResult], junit: dict[str, int] | None,
           cov: tuple[list, dict] | None, started: dt.datetime) -> str:
    sha = git("rev-parse", "HEAD") or "(git 정보 없음)"
    branch = git("rev-parse", "--abbrev-ref", "HEAD") or "-"
    dirty = git("status", "--porcelain", "--untracked-files=no")
    tz = started.astimezone().strftime("%Z %z")
    L: list[str] = []
    L.append("# 시험 재현 보고서")
    L.append("")
    L.append("> 자동 생성 파일입니다. 손으로 고치지 않습니다. 다시 만들기: `python evaluation/make_test_report.py`  ")
    L.append("> CI(`.github/workflows/tests.yml`)와 같은 세 명령을 실행한 실제 출력입니다.")
    L.append("")
    L.append("## 측정 환경")
    L.append("")
    L.append("| 항목 | 값 |")
    L.append("|---|---|")
    L.append(f"| 측정 커밋 | `{sha}` (브랜치 `{branch}`) |")
    L.append(f"| 작업 트리 | {'추적 파일에 커밋하지 않은 변경 있음' if dirty else '커밋과 같음 (추적 파일 변경 없음)'} |")
    L.append(f"| 측정 시각 | {started.strftime('%Y-%m-%d %H:%M:%S')} ({tz}) |")
    L.append(f"| OS | {platform.platform()} |")
    L.append(f"| Python | {platform.python_version()} ({platform.python_implementation()}) |")
    L.append("")
    L.append("| 패키지 | 버전 |")
    L.append("|---|---|")
    for name, ver in package_versions():
        L.append(f"| {name} | {ver} |")
    L.append("")
    L.append("## 결과 요약")
    L.append("")
    L.append("| 단계 | 명령 | 결과 | 시간 |")
    L.append("|---|---|---|---:|")
    for st in steps.values():
        L.append(f"| {st.name} | `{fmt_cmd(st.command)}` | {'✅ 통과' if st.ok else f'❌ 실패 (종료 코드 {st.returncode})'} | {st.seconds:.1f}초 |")
    L.append("")
    L.append("## pytest")
    L.append("")
    if junit:
        L.append(f"- 전체 {junit['tests']}개: 통과 **{junit['passed']}**, 실패 {junit['failures']}, 오류 {junit['errors']}, 건너뜀 {junit['skipped']}")
    else:
        L.append("- JUnit XML을 읽지 못해 개수를 집계하지 못했습니다 (아래 출력 참고).")
    L.append("")
    L.append("```text")
    L.append(steps["pytest"].tail())
    L.append("```")
    L.append("")
    L.append("### 커버리지 (agents/·core/, 문장+분기, `pyproject.toml` 설정)")
    L.append("")
    if cov:
        rows, totals = cov
        L.append("| 파일 | 문장 | 놓친 문장 | 분기 | 부분 분기 | 커버리지 |")
        L.append("|---|---:|---:|---:|---:|---:|")
        for fname, stmts, miss, br, part, pct in rows:
            L.append(f"| `{fname}` | {stmts} | {miss} | {br} | {part} | {pct:.0f}% |")
        L.append(f"| **합계** | {totals.get('num_statements', 0)} | {totals.get('missing_lines', 0)} | "
                 f"{totals.get('num_branches', 0)} | {totals.get('num_partial_branches', 0)} | "
                 f"**{totals.get('percent_covered', 0.0):.0f}%** |")
    else:
        L.append("커버리지 JSON을 읽지 못했습니다.")
    L.append("")
    L.append("## ruff")
    L.append("")
    L.append("```text")
    L.append(steps["ruff"].tail())
    L.append("```")
    L.append("")
    L.append("## 시연 벤치마크 재현 확인")
    L.append("")
    L.append("`results/benchmark.json`의 결정적 결과(`deterministic`)와 지금 다시 계산한 값을 비교합니다.")
    L.append("")
    L.append("```text")
    L.append(steps["benchmark"].tail())
    L.append("```")
    L.append("")
    L.append("## 이 보고서가 다루지 않는 것")
    L.append("")
    L.append("- 홀드아웃 평가(`evaluation/run_holdout.py`)는 인터넷과 VitalDB 다운로드가 필요해 포함하지 않았습니다. 결과는 `results/holdout.md`(2026-12-01 실행)를 봅니다.")
    L.append("- 이 시험들은 규칙이 설계대로 동작하는지 확인하며, 독립 임상 검증을 대체하지 않습니다.")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="보고서 저장 경로 (기본: results/test-report.md)")
    args = ap.parse_args()

    if not (REPO / "pyproject.toml").is_file() or not (REPO / "evaluation" / "run_demo_benchmark.py").is_file():
        print(f"저장소 최상위를 찾지 못했습니다: {REPO}", file=sys.stderr)
        return 2
    if sys.version_info[:2] != (3, 13):
        print(f"주의: 프로젝트 기준은 Python 3.13입니다 (지금 {platform.python_version()}). 보고서에 실제 버전을 적습니다.",
              file=sys.stderr)

    out = Path(args.out).resolve()
    started = dt.datetime.now().astimezone()
    with tempfile.TemporaryDirectory(prefix="ai-addict-report-") as tmp:
        tmpdir = Path(tmp)
        env = dict(os.environ, PYTHONUTF8="1", COVERAGE_FILE=str(tmpdir / ".coverage"))
        junit_path, cov_json = tmpdir / "junit.xml", tmpdir / "coverage.json"
        py = sys.executable
        steps = {
            "pytest": run_step("pytest (커버리지)", [py, "-m", "pytest", "--cov", "--cov-report=term",
                                                   f"--cov-report=json:{cov_json}", f"--junitxml={junit_path}",
                                                   "-p", "no:cacheprovider"], env),
            "ruff": run_step("ruff", [py, "-m", "ruff", "check", ".", "--no-cache"], env),
            "benchmark": run_step("벤치마크 재현", [py, "evaluation/run_demo_benchmark.py", "--check"], env),
        }
        # 보고서에는 임시 경로 대신 CI와 같은 형태의 명령을 적는다
        steps["pytest"].command = [py, "-m", "pytest", "--cov"]
        steps["ruff"].command = ["ruff", "check", "."]
        text = render(steps, parse_junit(junit_path), parse_coverage(cov_json), started)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    failed = [s.name for s in steps.values() if not s.ok]
    print(f"저장: {out}")
    print("결과:", "모두 통과" if not failed else "실패 — " + ", ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
