from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
_ENV_KEY = "ORGANIC_SYNTHESIS_FRESHNESS_CHECKED"
_checked: Optional[bool] = None


def _git(*args: str, timeout: float = 10.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False,
    )


def _stop(message: str) -> bool:
    print("=" * 72)
    print("저장소 사본 확인 — 중단")
    print(message)
    print("=" * 72)
    return False


def _ancestor(older: str, newer: str) -> Optional[bool]:
    result = _git("merge-base", "--is-ancestor", older, newer)
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    return None


def _count(revision_range: str) -> Optional[int]:
    result = _git("rev-list", "--count", revision_range)
    if result.returncode != 0:
        return None
    try:
        return int(result.stdout.strip())
    except ValueError:
        return None


def check_and_report() -> bool:
    """Check that this is a clean, current main checkout before report work."""
    global _checked
    if os.environ.get(_ENV_KEY) == "1":
        return True
    if _checked is not None:
        return _checked

    if not (ROOT / ".git").exists():
        _checked = _stop(
            "이 폴더는 Git 클론이 아니다. 다음 명령으로 저장소를 한 번만 받는다.\n"
            "git clone https://github.com/Ayoon03/organic_synthesis\n"
            "받은 폴더 안으로 이동한 뒤 다시 실행한다. 저장소 안에서 다시 clone하지 않는다."
        )
        return _checked

    branch = _git("symbolic-ref", "--quiet", "--short", "HEAD")
    location = str(ROOT)
    if branch.returncode != 0:
        _checked = _stop("detached HEAD 상태다. 저장소 위치: %s" % location)
        return _checked
    current_branch = branch.stdout.strip()
    if current_branch != "main":
        _checked = _stop(
            "현재 브랜치는 %s다 (main이 아님). 저장소 위치: %s"
            % (current_branch, location)
        )
        return _checked

    status = _git("status", "--porcelain")
    if status.returncode != 0:
        _checked = _stop("작업 트리 상태를 확인할 수 없다. 저장소 위치: %s" % location)
        return _checked
    dirty = [line.rstrip() for line in status.stdout.splitlines() if line.strip()]
    if dirty:
        shown = dirty[:10]
        suffix = "\n외 %d개" % (len(dirty) - len(shown)) if len(dirty) > len(shown) else ""
        _checked = _stop(
            "수정된 파일이 있어 이 사본으로 진행하지 않는다. 저장소 위치: %s\n%s%s"
            % (location, "\n".join(shown), suffix)
        )
        return _checked

    try:
        remote = _git("ls-remote", "origin", "main", timeout=10.0)
    except subprocess.TimeoutExpired:
        print("원격 확인 불가(10초 시간 초과). 현재 로컬 사본으로 계속 진행한다.")
        _checked = True
        os.environ[_ENV_KEY] = "1"
        return True
    except OSError:
        print("원격 확인 불가(git ls-remote 실행 오류). 현재 로컬 사본으로 계속 진행한다.")
        _checked = True
        os.environ[_ENV_KEY] = "1"
        return True
    if remote.returncode != 0:
        print("원격 확인 불가(git ls-remote 오류). 현재 로컬 사본으로 계속 진행한다.")
        _checked = True
        os.environ[_ENV_KEY] = "1"
        return True

    remote_line = next((line for line in remote.stdout.splitlines()
                        if line.rstrip().endswith("refs/heads/main")), None)
    if not remote_line:
        print("원격 확인 불가(origin에 main 브랜치가 응답하지 않음). 현재 로컬 사본으로 계속 진행한다.")
        _checked = True
        os.environ[_ENV_KEY] = "1"
        return True
    remote_head = remote_line.split()[0]

    head = _git("rev-parse", "HEAD")
    if head.returncode != 0:
        _checked = _stop("현재 커밋을 확인할 수 없다. 저장소 위치: %s" % location)
        return _checked
    local_head = head.stdout.strip()
    if local_head == remote_head:
        print("사본 최신 — %s" % local_head)
        _checked = True
        os.environ[_ENV_KEY] = "1"
        return True

    # ls-remote does not download objects. Use the cached tracking ref when it
    # still names the same remote tip; this gives exact ahead/behind counts
    # without fetching.
    tracking = _git("rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    comparison = remote_head if _git("cat-file", "-e", remote_head + "^{commit}").returncode == 0 else None
    if comparison is None and tracking.returncode == 0 and tracking.stdout.strip() == remote_head:
        comparison = "refs/remotes/origin/main"

    if comparison:
        local_is_older = _ancestor(local_head, comparison)
        remote_is_older = _ancestor(comparison, local_head)
        if local_is_older is True:
            behind = _count(local_head + ".." + comparison)
            if behind is not None:
                _checked = _stop("로컬 사본이 원격보다 %d개 커밋 뒤처졌다.\ngit pull\n저장소 위치: %s" % (behind, location))
            else:
                _checked = _stop("로컬 사본이 원격보다 뒤처졌다.\ngit pull\n저장소 위치: %s" % location)
            return _checked
        if remote_is_older is True:
            ahead = _count(comparison + ".." + local_head)
            amount = "%d개 커밋 앞서 있다" % ahead if ahead is not None else "앞서 있다"
            _checked = _stop("로컬 사본이 원격보다 %s. push 또는 pull 후 다시 실행한다.\n저장소 위치: %s" % (amount, location))
            return _checked
        left_right = _git("rev-list", "--left-right", "--count", local_head + "..." + comparison)
        detail = ""
        if left_right.returncode == 0:
            bits = left_right.stdout.split()
            if len(bits) == 2:
                detail = " (로컬만 %s개, 원격만 %s개 커밋)" % (bits[0], bits[1])
        _checked = _stop("로컬과 원격 main이 갈라져 있다%s. pull로 통합한 뒤 다시 실행한다.\n저장소 위치: %s" % (detail, location))
        return _checked

    _checked = _stop(
        "원격 main과 로컬 HEAD가 다르며 원격 커밋 객체가 없어 앞섬·뒤처짐을 세지 못했다.\n"
        "git pull로 맞춘 뒤 다시 실행한다. 저장소 위치: %s" % location
    )
    return _checked
