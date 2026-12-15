# -*- coding: utf-8 -*-
"""Generate docs/SOURCES.md from installation-status.json.

The weights and stock files are 1 GB+, so they are not committed.  This writes
down exactly where each one came from and its sha256, which is what a reproducer
actually needs.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STATUS_KO = {
    "real_inference_pass": "실제 추론 성공",
    "offline_replay_pass_live_requires_api_key": "오프라인 replay만 성공, 실제 생성은 API 키 필요",
}

OWNER = {
    "uspto_filter_model.onnx": "AiZynthFinder public-data",
    "uspto_model.onnx": "AiZynthFinder public-data",
    "uspto_ringbreaker_model.onnx": "AiZynthFinder public-data",
    "zinc_stock.hdf5": "AiZynthFinder public-data",
    "uspto_ringbreaker_templates.csv.gz": "AiZynthFinder public-data",
    "uspto_templates.csv.gz": "AiZynthFinder public-data",
    "buchwald-hartwig-xgb-model.json": "DRFP 저장소의 학습된 수율 회귀기",
}


def main():
    status = json.loads((ROOT / "installation-status.json").read_bytes().decode("utf-8-sig"))
    out = []
    out.append("# 원본 출처와 해시\n")
    out.append("이 저장소에는 코드와 실행 결과만 올린다. 모델 가중치와 재고 데이터베이스는 "
               "합쳐서 1 GB가 넘어 올리지 않았다. 아래 표의 출처에서 받은 뒤 sha256으로 "
               "같은 파일인지 확인하면 된다.\n")
    out.append("검증 시각: `%s`  \n환경: %s\n" % (status.get("verified_at"), status.get("platform")))

    out.append("\n## 모델 저장소와 고정 커밋\n")
    out.append("| 모델 | 원본 | 커밋 | 이번 과제 실행 상태 |")
    out.append("|---|---|---|---|")
    for m in status.get("models", []):
        out.append("| %s | %s | `%s` | %s |" % (
            m.get("name"), m.get("source"), (m.get("commit") or "")[:12],
            STATUS_KO.get(m.get("status"), m.get("status"))))

    out.append("\n각 커밋에서 실제로 받은 소스·가중치 파일 목록과 Git blob 해시는 실행 환경의 "
               "`source-manifests/` 아래에 있다.\n")

    assets = status.get("assets", [])
    total = sum(a.get("bytes", 0) for a in assets)
    out.append("\n## 커밋하지 않은 대용량 파일 (%d개, 합계 %.2f GB)\n" % (len(assets), total / 1e9))
    out.append("| 파일 | 크기 | 출처 | sha256 |")
    out.append("|---|---|---|---|")
    for a in sorted(assets, key=lambda x: -x.get("bytes", 0)):
        name = a["path"].replace("/", "\\").split("\\")[-1]
        size = a.get("bytes", 0)
        size_s = ("%.1f MB" % (size / 1e6)) if size >= 1e5 else ("%.0f kB" % (size / 1e3))
        owner = OWNER.get(name)
        if not owner:
            low = a["path"].lower()
            if "parrot" in low:
                owner = "Parrot 체크포인트"
            elif "rxn_yields" in low:
                owner = "rxn_yields 체크포인트"
            elif "context_recommender" in low or "askcos" in low:
                owner = "ASKCOS context_recommender 가중치"
            elif "drfp" in low:
                owner = "DRFP 저장소"
            else:
                owner = "모델 저장소 부속 파일"
        out.append("| `%s` | %s | %s | `%s` |" % (name, size_s, owner, a.get("sha256")))

    out.append("\n내려받는 방법은 각 저장소의 안내를 따른다. AiZynthFinder의 public-data는 "
               "`download_public_data` 명령으로 받고, 나머지는 해당 저장소의 체크포인트 "
               "배포 위치에서 받는다. 설치 자동화는 실행 환경의 `install.ps1`에 있다.\n")

    notes = status.get("notes")
    if notes:
        out.append("\n## 설치 시 주의\n")
        if isinstance(notes, list):
            for n in notes:
                out.append("- %s" % n)
        else:
            out.append(str(notes))

    out.append("\n## 올리지 않는 것\n")
    out.append("- API 키. `UPSTAGE_API_KEY`와 `GEMINI_API_KEY`는 환경변수로만 전달하며 "
               "어떤 파일에도 저장하지 않는다.")
    out.append("- 모델별 가상환경(`envs/`), 저장소 체크아웃(`repos/`), 휠 캐시(`wheelhouse/`).")
    out.append("- `Parrot-USPTO.zip` 같은 배포 아카이브.")

    p = ROOT / "docs" / "SOURCES.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
