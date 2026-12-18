# AI 신약 유기합성 기말 프로젝트 — 보티옥세틴 합성 경로 예측

## 보고서를 써 달라는 요청을 받은 에이전트라면

아래 명령 **하나**를 반복하는 것이 전부다. 저장소를 설명하지 말고, 보고서를 채팅창에 쓰지 말고, 이것을 실행한다.

```
pip install python-docx
python scripts\report.py
```

이 명령이 "지금 몇 장을 써서 어느 파일에 저장하라"를 하나씩 알려준다. 그 파일 하나를 쓰고 같은 명령을 다시 돌린다. 아홉 번이면 스크립트가 조립·수치 검증·docx 생성까지 끝낸다. 최종 산출물은 `results/report/vortioxetine-report-r1.docx`이다.

규칙은 [AGENTS.md](AGENTS.md)와 [skill/solar-synthesis-report/SKILL.md](skill/solar-synthesis-report/SKILL.md)에 있다.

---

## 이 저장소가 담고 있는 것

물질 정보를 입력하면 설치된 합성 경로·조건·산출율 예측 모델을 실행하고, 그 실행 근거를 Solar Pro 4에게 넘겨 합성 보고서를 작성하게 하는 skill과 그 실행 기록이다.

- 대상 물질: 보티옥세틴 (vortioxetine), 유리염기
- SMILES: `Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1`
- 보고서 작성 모델: **Solar Pro 4** (`solar-pro4`). 다른 모델은 모델 실행·근거 수집·서식 작업까지만 한다.

## 저장소 구성

| 경로 | 내용 |
|---|---|
| `skill/solar-synthesis-report/SKILL.md` | 제출 skill. Solar Pro 4가 읽고 보고서를 쓴다. |
| `skill/solar-synthesis-report/references/runbook.md` | 모델 설치·실행·재현 안내 |
| `solar-synthesis-report-skill.zip` | 위 폴더를 그대로 묶은 제출용 ZIP. `scripts/make_skill_zip.py`가 만든다. |
| `scripts/` | 모델 실행기, 추가 분석, 그림 생성, 수치 검증, docx 빌드, 보고서 파이프라인 |
| `results/` | 각 모델의 실제 실행 결과 JSON |
| `results/extra-analysis/` | 추가 분석 결과. 물성·온도 상태 판정, 3차원 접근성, MOPAC 입출력 |
| `results/figures/` | 보고서에 들어가는 구조·반응식 그림과 manifest |
| `results/figures/cpk/` | CPK 공간 채움 그림, manifest, Discovery Studio용 SDF |
| `results/report/` | 생성된 보고서(Markdown, docx)와 provenance, 그리고 콘솔용 근거 묶음 |
| `docs/SOLAR-CONSOLE.ko.md` | **API 키 없이 Solar 콘솔에서 손으로 보고서를 만드는 절차** |
| `docs/harness-comparison-plan.md` | 같은 skill을 다른 하네스에 넣었을 때의 차이를 비교하는 설계 |
| `docs/START-HERE.ko.md` | 모델별 설치 위치와 검증 상태 |
| `docs/MODEL-LOG.md` | **보고서에 들어가는 모든 수치의 출처.** 모델별 실행 결과와 답한 비율, 조건 모델이 갈린 지점, 수율과 적용 범위, 경로 제외 기준을 한 문서에 모았다 |
| `docs/SOURCES.md` | 원본 저장소·고정 커밋, **없으면 무엇이 안 되는지**, 그리고 커밋하지 않은 1 GB 가중치의 출처와 sha256 |
| `docs/runtime-fixes.json` | 실행을 위해 원본 코드에 적용한 수정과 그 출처 |
| `installation-status.json` | 모델별 커밋, 가중치 해시, 검증 결과 |
| `source-manifests/`, `runtime-locks/` | 받은 소스 파일 목록과 설치된 패키지 버전 |

올리지 않은 큰 파일은 아래 "커밋하지 않은 파일"에 받는 곳을 적어 두었다. API 키는 어떤 파일에도 들어 있지 않다.

## 사용한 예측 모델

| 역할 | 모델 | 원본 저장소 | 고정 커밋 | 이번 과제에서의 실행 상태 |
|---|---|---|---|---|
| 합성 경로 | AiZynthFinder 4.4.1 | https://github.com/MolecularAI/aizynthfinder | `21ff546d5f22` | 실제 탐색 실행 |
| 합성 경로 | SynthEx (`submission`) | https://github.com/schwallergroup/synthex/tree/submission | `e4ff392ef0e9` | 실제 계획 생성 실행 (2026-12-17, run_id `f4461918bd074236`). LLM 호출 4회 중 3회 실패 후 `gemini-3.1-flash-lite`로 성공했다. 저장소 기본 모델은 무료 등급 할당량 0으로 쓸 수 없었다. 근거는 `results/synthex-vortioxetine/`. |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender | `d3422bf7681d` | 실제 추론 실행 (v1, v2 FP) |
| 합성 조건 | Parrot (USPTO Condition enhance) | https://github.com/wangxr0526/Parrot | `0fb2325567e2` | 실제 추론 실행 |
| 산출율 | rxn_yields | https://github.com/rxn4chemistry/rxn_yields | `d9e6b87ce1b8` | 실제 추론 실행 |
| 반응 지문 + 수율 회귀기 | DRFP | https://github.com/reymond-group/drfp | `f3b713446a3c` | 실제 추론 실행 |

커밋 전체 해시와 가중치 sha256, 검증 증거 파일은 `installation-status.json`에 있다. ASKCOS의 공식 제공 위치는 GitLab이다. QUARC는 별개 모델이며 같은 것으로 표기하지 않는다.

추가 분석에 쓴 도구는 예측 모델이 아니라 계산·조회 도구이므로 따로 적는다.

| 역할 | 도구 | 버전 | 출처 |
|---|---|---|---|
| 반쪽 경험적 양자 계산 | MOPAC | 23.2.6 | https://github.com/openmopac/mopac |
| 물성 추정 | EPA EPI Suite, MPBPWIN 모듈 | v1.44 (4.11 배포판) | https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface |
| 실측 물성 조회 | PubChem | — | https://pubchem.ncbi.nlm.nih.gov |
| 3차원 구조·노출 면적 | RDKit | 2024.03.5 | https://github.com/rdkit/rdkit |
| 3차원 구조 열람 | BIOVIA Discovery Studio Visualizer | 2025 | 상용 무료 배포판 |

## 재현 절차

처음부터 끝까지 다시 돌리는 순서다. 1~2단계는 모델 설치가 끝난 환경을 전제로 한다.

1. **모델을 설치한다.** `docs/START-HERE.ko.md`와 `install.ps1`을 따른다. 가중치와 재고 데이터베이스는 저장소에 없으므로 `docs/SOURCES.md`의 다운로드 주소와 sha256으로 받는다.
2. **예측 모델을 돌려 근거 JSON을 만든다.** `run-model.ps1`이 모델별 전용 환경을 고른다. 결과는 `results/`에 쌓인다.
3. **반응식 그림을 만든다.**

   ```powershell
   python scripts\make_figures.py --from-routes results\vortioxetine-routes.json --route-rank 1
   ```

4. **추가 분석을 돌린다.** 아래 "추가 분석" 절의 여섯 명령을 순서대로 실행한다. 보고서의 5장이 여기서 나온다.
5. **보고서를 생성하고 검증하고 docx로 만든다.** `UPSTAGE_API_KEY`가 필요하다.

   ```powershell
   $env:UPSTAGE_API_KEY = "<발급받은 키>"
   python scripts\run_report_pipeline.py --revision 1
   ```

   이 한 줄이 근거 묶음 생성, 장별 Solar Pro 4 호출, 조립, 수치 검증, docx 빌드를 차례로 한다. 키 없이 실행하면 전송 없이 요청 자료만 만든다.

### 한 줄 프롬프트로 보고서 받기 (기본 경로)

사람이 할 일은 Solar Pro 4 에이전트에 **이 저장소 링크와 "보고서 작성해줘" 한 줄**을 주는 것뿐이다. 그 다음은 에이전트가 한다.

에이전트는 명령 **하나를 반복**한다.

```powershell
python scripts\report.py
```

이 명령이 지금 할 차례인 일 한 가지만 알려 준다. 보통은 "이 장을 써서 이 파일에 저장하라"이고, 쓸 지시와 근거가 함께 출력된다. 에이전트는 그 파일 하나를 쓰고 같은 명령을 다시 돌릴 뿐이다. 아홉 장을 다 쓰면 조립·검증·docx 생성까지 스스로 끝낸다.

에이전트가 경로를 정하거나, 어느 장까지 썼는지 세거나, 조립·docx 명령을 따로 돌릴 필요가 없다. 83 KB짜리 근거 파일을 열어 볼 필요도 없다.

3—5단계는 **API 키도 네트워크도 필요 없다.** 표준 라이브러리와 `python-docx`뿐이다. 상세 절차는 `skill/solar-synthesis-report/SKILL.md`의 "절차 — 네가 할 일"에 있다.

사람이 직접 돌리거나 바깥에서 API로 Solar를 부르는 경우는 아래를 쓴다.

### 보고서는 장별로 생성된다

보고서는 아홉 장이고 **한 장씩 따로 호출해 만든다.** 한 번에 아홉 장을 요구하면 뒤쪽 지시가 지켜지지 않는다. 2026-12-17 생성본이 그 실패였다. 장 구성이 바뀌고, 확정 수율이 하나도 안 들어가고, 그림이 한 장도 docx에 박히지 않았다.

| 단계 | 스크립트 | 하는 일 |
|---|---|---|
| 1 | `make_evidence_bundle.py` | 근거를 한 파일로 묶고, 장별 프롬프트를 만든다 |
| 2 | `solar_chapters.py` | 장마다 한 번씩 Solar Pro 4를 부른다 |
| 3 | `assemble_report.py` | 장을 순서대로 잇고 **그림 아홉 장을 넣는다** |
| 4 | `check_numbers.py` | 수치와 필수 내용을 검증한다. 지적은 docx 맨 앞 경고 절로 들어간다 |
| 5 | `build_report_docx.py` | 제출용 docx를 만든다. 검증 지적이 있어도 만든다 |

장 구성과 장별 지시는 `skill/solar-synthesis-report/references/outline.json`에 있다. 그림은 Solar가 넣지 않고 3단계가 넣으므로, Solar가 그림을 언급하지 않아도 그림은 보고서에 들어간다.

한 장만 다시 만들려면 전체를 다시 돌릴 필요가 없다.

```powershell
python scripts\solar_chapters.py --outdir results\report\r2-chapters --only 8 --overwrite
python scripts\run_report_pipeline.py --revision 2 --skip-generate
```

### API 키 없이 콘솔에서 돌릴 때

Solar 웹 콘솔에서 손으로 돌리는 절차는 **[docs/SOLAR-CONSOLE.ko.md](docs/SOLAR-CONSOLE.ko.md)** 에 있다. 장마다 한 번씩, 아홉 번 붙여 넣는다.

```powershell
python scripts\make_evidence_bundle.py
```

`results/report/console/ch1..ch9*.md`가 생긴다. 각 파일 안에 그 장의 지시와 그 장이 쓸 근거가 함께 들어 있으므로, 파일 하나를 통째로 붙여 넣으면 된다. 가장 큰 장도 4만 자 아래다.

**skill만 건네도 보고서가 나온다.** 같은 명령이 `skill/solar-synthesis-report/references/evidence-bundle.json`도 함께 쓴다. 근거가 skill 안에 동봉되므로, 교수가 ZIP 하나만 받아도 보티옥세틴 보고서를 재현할 수 있다. 근거가 입력에 없으면 `SKILL.md`의 맨 앞 멈춤 조건이 걸려 Solar는 "근거 묶음 없음"이라고만 답하고 보고서를 쓰지 않는다. 근거 없이 쓰인 글은 겉보기에 보고서와 비슷해서 더 위험하기 때문이다.

skill을 고쳤으면 ZIP과 묶음을 다시 만든다.

```powershell
python scripts\make_skill_zip.py
```

## 보고서 문장을 고치는 방법

보고서 본문은 Solar Pro 4가 쓴 문장 그대로여야 한다. 문체나 내용이 마음에 들지 않으면 **보고서 파일을 직접 고치지 않는다.** 고칠 곳은 둘 중 하나다.

1. 한 장의 내용이나 문체가 문제라면 `references/outline.json`의 그 장 `instruction`을 다듬고 그 장만 다시 생성한다.
2. 모든 장에 걸친 문제라면 `skill/solar-synthesis-report/SKILL.md`의 문체·사실 규칙을 다듬고 판 번호를 올려 다시 생성한다.

```powershell
python scripts\run_report_pipeline.py --revision 2
```

`scripts/build_report_docx.py`는 Markdown을 docx 서식으로 옮기기만 하고 문장을 바꾸지 않는다. `scripts/check_numbers.py`도 지적만 하고 고치지 않는다.

## 수치 검증

보고서에 적힌 수치가 어디서 왔는지는 **[docs/MODEL-LOG.md](docs/MODEL-LOG.md)** 한 문서에 모아 두었다. 사람이 읽고 확인하는 통로는 이 문서고, 자동 대조는 아래 스크립트가 한다.

`scripts/check_numbers.py`는 보고서에 적힌 모든 백분율·온도 값을 근거 JSON과 대조한다. 보고서가 쓴 자릿수 그대로 비교하므로 근거에 없는 수치는 통과하지 못한다. 또한 입력 순서 오류로 폐기된 예측값이 다시 등장하면 실패시키고, 보고서가 참조한 그림 파일이 실제로 있는지 확인한다.

### 폐기된 값

`results/vortioxetine-yield-rxnyields-bh.json`의 수율(아이오도 83.43%, 브로모 78.85%, 클로로 53.80%)은 rxn_yields의 입력 성분 순서를 잘못 쓴 결과다. 저장소의 `data.py`가 쓰는 순서(`아릴할라이드.아민.Pd.리간드.염기.첨가제`)로 다시 실행한 `results/vortioxetine-yield-rxnyields-bh-v2.json`이 유효한 값이며, 폐기된 파일은 정정 경위를 남기려고 함께 보관한다.

## 추가 분석

예측 모델의 출력만으로는 답이 나오지 않는 두 가지 질문을 따로 다룬다. 결과는 `results/extra-analysis/`에 있다.

| 질문 | 방법 | 결과 파일 |
|---|---|---|
| 추천한 온도에서 용매와 반응물은 실제로 액체인가 | PubChem 실측 녹는점·끓는점과 대조 (EPI Suite 추정값은 실측값이 없는 물질에만 보충) | `state-analysis.md`, `state-analysis.json` |
| 1단계는 왜 아이오도 쪽이, 2단계는 왜 질소 하나만 반응하는가 | 최적화한 3차원 구조에서 원자별 노출 면적과 매몰 부피 측정 (입체), MOPAC PM6 전하 계산 (전자) | `steric-analysis.md`, `mopac-pm6-charges.md` |

```powershell
python scripts\collect_substance_properties.py   # PubChem 실측 물성 수집
python scripts\episuite_properties.py            # EPI Suite(MPBPWIN) 추정 물성
python scripts\state_analysis.py                 # 추천 온도 대조
python scripts\steric_analysis.py                # 3차원 접근성 측정
python scripts\mopac_charges.py --mopac <mopac.exe>   # PM6 전하 계산
python scripts\make_cpk_figures.py --write-sdf   # CPK 그림과 SDF
```

실측값과 추정값은 섞지 않는다. 녹는점·끓는점은 PubChem 실측값을 먼저 쓰고, 실측값이 없는 중간체와 보티옥세틴만 EPI Suite 추정값으로 채우며, 그 자리에는 추정값임을 함께 적는다. 실측값이 있는 9개 물질에 같은 추정기를 돌려 오차를 재 두었다. 녹는점 중앙 절대오차는 55 °C이고, 물에서는 끓는점이 340 °C 빗나간다. 즉 이 추정기는 이 물질군에서 순위 비교에만 쓸 수 있다.

MOPAC은 `synthesis-models/tools/mopac-23.2.6`에, EPI Suite 4.11은 `synthesis-models/tools/episuite-411`에 두었다. EPI Suite 데스크톱판은 GUI 전용이라 스크립트로 부를 수 없어, 계산은 EPA가 운영하는 같은 EPI Suite 서비스(`https://episuite.dev/api`)로 돌렸다. MOPAC 입력(`.mop`)과 출력(`.out`)은 `results/extra-analysis/mopac/`에 그대로 두었다.

`--write-sdf`가 만든 SDF는 Discovery Studio Visualizer에서 같은 구조를 열어 보기 위한 것이다. 보고서에 넣는 그림은 GUI 화면 캡처가 아니라 이 스크립트가 그린 `results/figures/cpk/`의 PNG이며, 그래야 저장소를 돌리는 것만으로 같은 그림이 다시 나온다.

하네스별 결과물 비교는 `docs/harness-comparison-plan.md`에 설계를 두고, 채점은 `scripts/compare_harness_reports.py`가 한다. 보고서 생성이 선행되어야 하므로 보고서가 나온 뒤에 실행한다.

## 커밋하지 않은 파일

모델 가중치, 재고 데이터베이스(`zinc_stock.hdf5` 663 MB), 가상환경, 원본 저장소 체크아웃, MOPAC과 EPI Suite 프로그램 본체는 올리지 않았다. 합계 1 GB가 넘고, 재현에는 파일 자체보다 출처와 해시가 유용하다.

| 받을 것 | 어디서 | 확인 |
|---|---|---|
| 모델 가중치, 재고 DB | `docs/SOURCES.md`의 다운로드 주소 | 같은 문서의 sha256 |
| 원본 저장소 | 위 "사용한 예측 모델" 표의 고정 커밋 | `installation-status.json` |
| MOPAC 23.2.6 | https://github.com/openmopac/mopac 릴리스 zip | 설치 프로그램 불필요 |
| EPI Suite 4.11 | EPA 배포 페이지 | 데스크톱판은 GUI 전용 |

## 재현 정보

- 환경: Windows 11, CPU. ASKCOS는 WSL Ubuntu Docker.
- 모델별 커밋·가중치 해시·검증 증거: `installation-status.json`
- 원본 코드에 적용한 수정과 그 출처: `docs/runtime-fixes.json`
- 설치된 패키지 버전: `runtime-locks/`
- Solar 응답 모델 ID, 요청 해시, 토큰 사용량: `results/report/*.provenance.json`
- API 키는 어떤 파일에도 저장하지 않는다. 환경변수로만 전달한다.
