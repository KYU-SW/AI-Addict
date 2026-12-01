"""README에 적힌 기존 검증 스크립트 5개를 pytest에서 그대로 실행.

각 스크립트는 별도 프로세스로 돌린다.
- test_demo_clips.py는 '배포 서버 경로에서 pandas를 불러오지 않음'을 검사하므로,
  pandas를 쓰는 test_real_replayer.py나 다른 테스트와 같은 프로세스에서 돌리면 안 된다.
- 'python test_xxx.py' 실행 방식도 그대로 유지된다 (이 파일은 그 방식을 감쌀 뿐).
"""

from __future__ import annotations

import functools
import os
import subprocess
import sys

import pytest

from tests.conftest import ROOT

SCRIPTS = {
    "test_integrity.py": "무결성 검사 5개 묶음의 모든 확인 항목 통과",
    "test_boot.py": "모든 확인 항목 통과",
    "test_timeline.py": None,
    "test_real_replayer.py": None,
    "test_demo_clips.py": "실제 데이터 연동·메모리 검증 통과",
}


@functools.lru_cache(maxsize=None)
def run_script(script: str) -> subprocess.CompletedProcess:
    """스크립트를 별도 프로세스로 한 번만 실행하고 결과를 재사용."""
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, script], cwd=ROOT, env=env,
        capture_output=True, text=True, encoding="utf-8", timeout=900,
    )


@pytest.mark.slow
@pytest.mark.parametrize("script", list(SCRIPTS))
def test_legacy_script_passes(script):
    proc = run_script(script)
    output = proc.stdout + proc.stderr
    assert proc.returncode == 0, f"{script} 실패 (종료 코드 {proc.returncode})\n{output[-3000:]}"
    expected = SCRIPTS[script]
    if expected:
        assert expected in output, f"{script} 출력에 '{expected}' 없음\n{output[-2000:]}"


@pytest.mark.slow
def test_demo_clips_timeline_checks_all_pass():
    """test_demo_clips.py의 D-07 타임라인 대조 항목이 모두 ✓인지 (✗는 실패로 멈추지 않으므로 여기서 확인)."""
    proc = run_script("test_demo_clips.py")
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    section = proc.stdout.split("[시연 타임라인 D-07 대조]", 1)[1]
    lines = [ln.strip() for ln in section.splitlines() if ln.strip().startswith(("✓", "✗"))]
    assert len(lines) == 8
    assert all(ln.startswith("✓") for ln in lines), "\n".join(lines)
