---
name: solar-synthesis-report
description: 합성 경로·합성 조건·산출율 예측 결과를 바탕으로 Solar Pro 4가 합성 보고서를 작성하고 docx 파일까지 만든다. "보고서 작성해줘"처럼 짧은 요청이나 이 저장소 링크만 주어진 경우에도 이 skill을 쓴다. 물질을 지정받지 않으면 동봉된 근거의 물질(보티옥세틴)로 쓴다. 물질 이름이나 SMILES를 받으면 그 물질로 쓴다. 저장소 구조를 설명하는 문서가 아니라 합성 보고서를 만드는 것이 목적이다.
---

# 멈춤 조건 — 이것부터 읽는다

**근거가 입력에 없으면 보고서를 쓰지 않는다.** 아래 둘 중 하나가 손에 있어야 한다.

1. 사용자가 이번 요청에 함께 준 결과 JSON 또는 `evidence-bundle.json`.
2. 이 skill 폴더의 [references/evidence-bundle.json](references/evidence-bundle.json). 보티옥세틴 실행 근거가 그대로 들어 있다. 대상 물질이 보티옥세틴이면 이 파일만으로 보고서를 쓸 수 있다.

둘 다 없거나, 요청받은 물질이 동봉된 근거의 물질과 다르면 **보고서를 쓰지 말고 아래 한 줄만 답한다.**

> 근거 묶음 없음. `references/evidence-bundle.json` 또는 사용자가 실행한 결과 JSON이 입력에 있어야 보고서를 작성할 수 있다.

그 밖에 어떤 글도 쓰지 않는다. 특히 **저장소 설명, README 요약, 폴더 구조 설명, 모델 소개로 보고서를 대신하지 않는다.** 2026년 12월 17일 생성본이 정확히 이 실패였다. 근거 없이 쓰인 글은 겉보기에 보고서와 비슷해서 더 위험하다. 웹에서 찾은 저장소 페이지나 일반 지식으로 수치를 채우는 것도 같은 실패다.

근거가 있더라도 **거기 없는 수치는 쓰지 않는다.** 실행되지 않은 모델은 미실행으로 적는다.

# Solar Pro 4 합성 경로 보고서

최종 보고서의 작성 모델은 **Solar Pro 4**여야 한다. 다른 모델은 설치·코드·근거 준비까지만 수행할 수 있다. 현재 실행 모델이 Solar Pro 4가 아니면 최종 보고서를 대신 작성하거나 작성자 모델을 바꾸어 표시하지 말고, 근거와 이 SKILL.md를 Solar Pro 4에 전달한다. API 모델 ID는 `solar-pro4`이며 응답에 반환된 실제 모델 ID를 기록한다.

## 보고서는 한 번에 쓰지 않는다 — 장별로 쓴다

보고서는 아홉 장이고, **한 장씩 따로 생성한다.** 한 번에 아홉 장을 요구하면 뒤쪽 지시가 지켜지지 않는다. 2026년 12월 17일 생성본은 장 구성이 바뀌고, 필수 수치가 전부 빠지고, 그림이 한 장도 들어가지 않았다.

각 장의 제목·지시·쓸 근거·들어갈 그림은 [references/outline.json](references/outline.json)에 있다. 보고서의 내용 규칙은 그 파일이 가지고 있고, 이 파일은 절차만 가진다. **장 구성이나 장별 지시를 고칠 일이 있으면 `outline.json`을 고친다.**

| 장 | 제목 | 그림 |
|---|---|---|
| 1 | 이 보고서를 읽는 법 | — |
| 2 | 물질 선택 배경 | 1장 |
| 3 | 합성 경로 예측 | 4장 |
| 4 | 합성 조건 예측 | — |
| 5 | 산출율 예측 | 1장 |
| 6 | 구조와 물성으로 본 검토 | 3장 |
| 7 | 합성 실험에 대한 결론 | — |
| 8 | AI 모델의 성능과 한계 | — |
| 9 | 재현 정보 | — |

### 그림은 네가 넣지 않는다

**보고서 본문에 이미지 줄(`![...](...)`)을 쓰지 않는다.** 그림은 조립 단계에서 `outline.json`에 적힌 대로 자동으로 들어간다. 네가 할 일은 각 그림에 대해 `### 그림 <번호> 설명` 소제목을 달고 그 아래에 그림이 무엇을 보여 주는지 근거의 수치와 함께 쓰는 것이다.

전에는 Solar가 이미지 줄을 직접 쓰게 했고, 쓰지 않으면 docx에 그림이 하나도 들어가지 않았다. 이제는 네가 그림을 언급하지 않아도 그림은 들어간다. 대신 설명이 비면 그림만 덩그러니 남는다.

## 절차 — 네가 할 일

**이 절이 기본 경로다.** 너는 지금 저장소를 읽고 명령을 돌릴 수 있는 에이전트 안에서 실행 중일 가능성이 높다. 그렇다면 아래를 네가 직접 한다. 사람에게 시키지 않는다.

입력이 저장소 링크와 "보고서 작성해줘" 한 줄뿐이어도 아래를 끝까지 수행한다. 물질을 따로 지정받지 않았으면 동봉된 근거의 물질(보티옥세틴)로 쓴다. 되묻지 않는다.

### 0. 준비 확인

**저장소가 손에 있는지 먼저 본다.** 아래 명령은 모두 저장소 루트(`organic_synthesis/final`)에서 돌린다.

`scripts/build_report_docx.py`가 보이지 않으면 너는 skill 파일만 받은 상태다. 그러면 스크립트도 그림 파일도 없어서 docx를 만들 수 없다. 저장소를 먼저 받아 그 안으로 들어간다.

```
git clone https://github.com/Ayoon03/organic_synthesis
cd organic_synthesis/final
```

그 다음 python-docx를 확인한다. `python -c "import docx"`가 실패하면 `pip install python-docx`를 먼저 한다. 이것이 없으면 5단계에서 docx가 나오지 않는다.

제한된 환경이라 git도 pip도 돌지 않으면, 보고서를 쓰기 전에 **무엇이 없어서 docx를 만들 수 없는지 먼저 알린다.** 그 상태에서도 2단계까지는 할 수 있으므로, 장별 Markdown을 파일로 남기고 docx는 사람이 만들도록 명령을 알려 준다.

### 1. 근거를 손에 넣는다

이미 저장소를 읽을 수 있다면 `skill/solar-synthesis-report/references/evidence-bundle.json`이 그대로 근거다. 그 파일을 읽는다. 다시 만들 필요가 없다.

저장소를 고쳤거나 근거를 새로 돌렸다면 다시 묶는다.

```
python scripts/make_evidence_bundle.py
```

### 2. 장을 하나씩, 네가 쓴다

**여기서 API를 부르지 않는다.** 보고서를 쓰는 Solar Pro 4가 바로 너다. 네가 직접 쓴다.

`skill/solar-synthesis-report/references/outline.json`의 `chapters`를 순서대로 처리한다. 각 장마다:

1. 그 장의 `instruction`, `evidence_keys`, `figures`, `must_contain`을 읽는다.
2. 근거 묶음에서 `evidence_keys`에 해당하는 부분만 본다. 다른 장의 근거는 보지 않는다.
3. 그 장의 본문을 써서 **파일 하나에 저장한다.**

   ```
   results/report/r<판번호>-chapters/ch<번호>-<slug>.md
   ```

   `<slug>`는 outline.json의 `slug` 값이다. 예: `results/report/r2-chapters/ch3-routes.md`
4. 다음 장으로 넘어간다.

아홉 장을 아홉 개 파일로 쓴다. **한 번에 한 장씩, 파일 하나씩.** 아홉 장을 한 답변이나 한 파일에 몰아 쓰지 않는다. 그렇게 하면 뒤쪽 장의 지시가 지켜지지 않는다. 2026년 12월 17일 생성본이 그 실패였다.

각 장을 쓸 때 지키는 것:

- 그 장의 제목으로 시작하고, 그 장만 쓴다.
- 이미지 줄(`![...](...)`)을 쓰지 않는다. 그림은 3단계가 넣는다. 대신 `### 그림 <번호> 설명` 소제목을 달고 그 아래에 설명을 쓴다.
- 다른 장을 가리키는 연결 문장을 쓰지 않는다. 장은 따로 쓰이므로 어긋난다.
- 근거에 없는 수치를 쓰지 않는다.

### 3. 조립한다

```
python scripts/assemble_report.py --chapters results/report/r<판번호>-chapters --output results/report/vortioxetine-report-r<판번호>.md
```

장을 `outline.json` 순서로 잇고, 제목과 목차를 붙이고, **그림 아홉 장을 넣는다.** 아직 다 쓰지 못한 장이 있는데 중간 결과를 보고 싶으면 `--allow-partial`을 붙인다.

### 4. 검증한다

```
python scripts/check_numbers.py --report results/report/vortioxetine-report-r<판번호>.md --evidence results/report/evidence-bundle.json
```

근거에 없는 수치, 폐기값, 없는 그림뿐 아니라 **있어야 할 것이 없는 경우**도 잡는다. 장 아홉 개, 확정 수율 세 개, 그림 아홉 장, 장별 필수 내용, 저장소 설명서 표지어, 8장의 자평이 대상이다.

지적이 나오면 그 장만 다시 써서 같은 파일에 덮어쓰고 3단계부터 다시 한다. 보고서 조립본(`.md`)을 직접 고치지 않는다.

### 5. docx로 만든다

```
python scripts/build_report_docx.py --markdown results/report/vortioxetine-report-r<판번호>.md --output results/report/vortioxetine-report-r<판번호>.docx
```

**제출물은 docx다.** 답변 화면에 본문을 출력한 것은 제출물이 아니다. 이 명령을 돌려 파일이 실제로 생긴 것을 확인하기 전에는 끝난 것이 아니다.

검증에 걸려도 docx는 만든다. 제출물이 docx인데 파일이 안 나오면 무엇이 잘못됐는지 볼 수조차 없기 때문이다. 지적이 있으면 문서 맨 앞에 "검증 미통과" 경고 절이 붙는다. 그 절은 빌드 스크립트가 넣은 것이지 보고서 본문이 아니며, 제출본에는 없어야 한다.

### 답변에 보고서 본문을 넣지 않는다

긴 글을 요구받았다고 해서 답변에 적으면 제출물이 하나도 남지 않는다. 본문이 들어가는 곳은 언제나 파일이다. **답변 안에 보고서 본문이 들어가 있으면 그 실행은 실패다.** 답변에는 아래 "완료 점검"의 항목만 짧게 적는다.

### 파일을 만들 수 없는 환경이라면

업로드한 문서만 읽는 웹 채팅 등에서는 위 절차를 밟을 수 없다. 그때는 한 장씩 요청받아 그 장만 쓰고, 요청받지 않은 장을 쓰거나 아홉 장을 한 답변에 몰아 쓰지 않는다. 사람이 장별로 붙여 넣는 보조 절차는 `docs/SOLAR-CONSOLE.ko.md`에 있다.

### API 키로 Solar를 외부에서 부르는 경우 (보조)

너 자신이 Solar가 아니라, 바깥에서 Solar를 호출해 보고서를 만들려는 도구라면 이 경로를 쓴다. `UPSTAGE_API_KEY`가 필요하다.

```
python scripts/run_report_pipeline.py --revision <판번호>
```

이 한 줄이 1~5단계를 차례로 한다. 에이전트 안에서 실행 중이라면 이 경로를 쓰지 않는다. 자기 자신을 API로 다시 부르는 셈이고, 키도 없다.

## 문장을 고치는 방법

**보고서 파일을 직접 고치지 않는다.** 과제 조건상 본문은 Solar Pro 4가 쓴 그대로여야 한다. 고칠 것은 둘 중 하나다.

1. 한 장의 내용이나 문체가 문제라면 `references/outline.json`의 그 장 `instruction`을 다듬고 **그 장만** 다시 생성한다.
2. 모든 장에 걸친 문제라면 이 파일의 해당 지침을 다듬고 전체를 다시 생성한다.

판 번호를 올려 저장하면 어떤 지침을 고쳐 무엇이 달라졌는지 대조할 수 있다.

## 보고서 생성 모델 설정

보고서를 생성할 때 쓴 모델 설정은 보고서 내용을 바꾸므로 재현 정보의 일부다. 아래 값을 고정하고, 9장에 그대로 적는다.

| 항목 | 값 | 비고 |
|---|---|---|
| 모델 ID | `solar-pro4-260806` (별칭 `solar-pro4`) | 응답의 `model` 필드로 실제 작성 모델을 확인한다 |
| 컨텍스트 길이 | 512K 토큰 | Solar Mini 4.5(`solar-mini-4-5-261203`)도 같다 |
| 최대 출력 토큰 | 128K 토큰 | |
| `reasoning_effort` | **`max`** | 아래 "추론 수준" 참조 |
| `max_tokens` | **32768 이상** | 장 하나의 예산이다. 아래 "출력 예산" 참조 |
| `temperature` | 0.1 | 재현성을 위해 낮게 둔다 |

### 추론 수준

`reasoning_effort`를 **생략하면 추론이 꺼진다.** `null`을 보내도 같다. 이 값을 지정하지 않은 채로 생성한 보고서는 추론 없이 쓴 글이므로, 지정했을 때와 다른 결과가 나온다.

- 추론 끔: `none`, `minimal`
- 추론 켬: `low`, `medium`, `high`, `xhigh`, `max`
- Solar Pro 4와 Solar Mini 4.5가 같은 사다리를 쓴다.

각 장은 수치를 적용 범위 판정과 묶어 옮기고, 모델이 갈린 지점을 비교해야 한다. 지침을 끝까지 읽고 지키는 일이 과제의 대부분이므로 **기본값은 `max`로 둔다.**

다만 높은 추론 수준이 항상 더 나은 글을 주지는 않는다. 수준을 확정하기 전에 **같은 근거·같은 skill로 `low`, `medium`, `max` 세 번 생성해 비교한다.** 비교 항목은 `docs/harness-comparison-plan.md`의 채점표를 그대로 쓴다. 결과가 가장 좋은 수준을 위 표의 값으로 바꿔 적고, 그 뒤로는 그 수준만 쓴다. 테스트 결과는 `results/report/reasoning-level-comparison.md`에 남긴다.

### 출력 예산

추론 토큰은 **출력(completion) 토큰에 포함된다.** `max_tokens`가 작으면 추론이 예산을 다 쓰고 `message.content`가 `null`로, `finish_reason`이 `length`로 돌아온다.

- 장별 생성이므로 한 번에 쓰는 분량은 A4 한 쪽에서 세 쪽이다. `max_tokens` 32768이면 추론 예산을 얹어도 넉넉하다.
- 생성 후 `finish_reason`이 `stop`인지, `message.content`가 비어 있지 않은지 확인한다. `length`로 끝났으면 그 장을 쓰지 말고 예산을 늘려 그 장만 다시 생성한다.
- `usage.completion_tokens_details.reasoning_tokens`와 `usage.prompt_tokens`를 provenance에 기록한다.

입력 쪽은 여유가 있다. 장별 프롬프트는 가장 큰 것도 4만 자 아래이므로 512K 컨텍스트의 일부만 쓴다. 근거를 잘라 넣지 않는다.

### 콘솔에서 생성할 때

웹 콘솔 플레이그라운드에서 돌릴 때도 같은 값을 손으로 맞춘다. 모델을 `solar-pro4`로, reasoning effort를 위 표의 값으로 설정한 뒤 붙여 넣는다. **설정을 맞추지 않으면 API로 생성한 보고서와 다른 글이 나오고, 재현이 되지 않는다.** 콘솔에서 생성했으면 어떤 설정을 썼는지 9장에 적는다.

## 실행 환경과 입력

먼저 [references/runbook.md](references/runbook.md)를 읽는다. 기본 설치 폴더는 사용자 홈의 `synthesis-models`이며 `SYNTHESIS_MODELS_HOME`으로 변경할 수 있다. `scripts/run-model.ps1`이 모델별 전용 환경을 선택한다. 업로드한 문서만 읽는 웹 채팅에는 로컬 프로그램 실행 권한이 생기지 않는다. 이 경우 사용자가 실행한 JSON 근거를 함께 제공받는다.

입력은 물질 이름, SMILES, 입체화학, 염/용매화물 정보다. 이름만 주어졌다면 공개 출처에서 구조를 확인하고 출처를 기록한다. 동명이성질체 등 구조가 확정되지 않으면 임의로 정하지 않는다. 입력 구조와 선택한 반응식을 구분한다. 조건·수율 모델에는 단일 물질 SMILES가 아닌 `반응물>시약>생성물` 반응 SMILES가 필요하다.

## 근거 수집

이미 실행된 근거가 있으면 이 절은 건너뛴다. 새 물질로 처음부터 돌릴 때의 순서다.

1. 설치 상태 파일과 실제 실행 결과를 확인한다. 다운로드 완료, import 성공, 오프라인 replay, 실제 모델 추론을 구별한다.
2. AiZynthFinder로 경로를 검색한다. `return_first: false`에 탐색 500회로 돌린다. 기본값이면 첫 해를 찾는 즉시 멈춰 비교할 후보가 남지 않는다. SynthEx는 보조 근거다. `submission` 브랜치를 사용하며 Gemini API 키(`GEMINI_API_KEY`)가 있을 때 실제 계획을 실행한다. `synthex-demo`는 모의 응답 재생이며 합성 예측 결과로 인용할 수 없다. 한 모델이 실패하면 실패 이유와 미실행 상태를 보고한다. SynthEx 실행 근거는 `results/synthex-vortioxetine/`의 `raw/`, `logs/`, `run-attempts.json`, `comparison.json`이다. SynthEx가 쓴 LLM 모델이 저장소 기본값과 다르면 그 교체 사실과 이유를 보고서에 적는다.
3. 선택한 경로의 단계별 반응식에 ASKCOS context_recommender와 Parrot를 적용하고 후보 순위·점수·온도 및 원시 결과 파일을 보존한다. Parrot USPTO 체크포인트는 온도를 예측하지 않는다. 모델이 반환하지 않은 시간·압력·당량 등을 추정해 채우지 않는다.
4. rxn_yields 및 DRFP 수율 회귀기의 학습 범위를 먼저 확인한다. 이 저장소가 실제로 쓴 체크포인트는 두 모델 모두 부흐발트–하트비히(Buchwald–Hartwig) C–N 아민화로 학습된 것이다.

   | 모델 | 체크포인트 | 학습 반응군 |
   |---|---|---|
   | rxn_yields | `trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10` | 부흐발트–하트비히 C–N (Dreher–Doyle HTE) |
   | DRFP + XGBoost | `repos/drfp/models/buchwald-hartwig-xgb-model.json` | 부흐발트–하트비히 C–N (Dreher–Doyle HTE) |

   따라서 C–N 아민화 단계만 반응 종류가 일치하고, C–S 커플링을 비롯한 다른 결합 형성 단계는 적용 범위 밖이다. rxn_yields 저장소에는 Suzuki–Miyaura와 USPTO 체크포인트도 함께 있으나 이번 보고서의 수율 값에는 쓰지 않았다. 체크포인트의 기준은 근거 JSON의 `model` 필드이며, 이 표와 근거 JSON이 어긋나면 근거 JSON이 원본이다. DRFP 지문 자체는 수율 모델이 아니다. 대상 반응의 적용 가능성을 확인할 수 없으면 수율은 **적용 범위 미확인/산출 불가**로 표시한다. 임의 수율을 대입하거나 지문 값을 수율로 바꾸지 않는다.
5. 구조 그림을 만든다. `python scripts/make_figures.py --from-routes <경로결과.json> --route-rank 1`이면 목표 구조와 단계별 반응식을 자동으로 그린다. 직접 구성한 사양은 `--spec <사양.json>`으로 넘긴다. 결과는 `results/figures/`와 `figures.manifest.json`이다. 그림은 근거에 실제로 등장하는 SMILES에서만 그린다. 새 그림을 추가했으면 `references/outline.json`의 해당 장 `figures`에도 넣는다. 거기 없는 그림은 보고서에 들어가지 않는다.
6. 구조와 물성으로 예측을 검토한다. 조건 모델은 온도를 추천하지만 그 온도에서 물질이 액체인지는 보지 않고, 경로 모델은 결합을 끊지만 왜 그 자리인지는 말하지 않는다. 다음 스크립트가 그 빈자리를 메운다.

   ```
   python scripts/collect_substance_properties.py        # PubChem 실측 녹는점·끓는점
   python scripts/episuite_properties.py                 # EPI Suite(MPBPWIN) 추정 물성
   python scripts/state_analysis.py                      # 추천 온도와 물질 상태 대조
   python scripts/steric_analysis.py                     # 3차원 접근성(SASA, 매몰 부피)
   python scripts/mopac_charges.py --mopac <mopac.exe>   # PM6 전하 분포
   python scripts/make_cpk_figures.py --write-sdf        # CPK 공간 채움 그림
   ```

   결과는 `results/extra-analysis/` 아래에 남는다. 실행하지 못한 항목은 비워 두고 보고서에 미실행으로 적는다. MOPAC이 없으면 전하 분석을 빼고, 추정하지 않는다.
7. API 키는 환경변수 `UPSTAGE_API_KEY`로 설정하고 보고서·로그·제출 ZIP에 넣지 않는다.

## 모든 장에 적용되는 문체

평가자가 읽는 기술 보고서다. 다음을 지킨다.

- 완결된 문장으로 쓴다. 명사 나열이나 화살표 축약(`A → B 확인`)을 본문에 쓰지 않는다. 표 안에서는 간결해도 된다.
- "~했다", "~이다" 체로 일관되게 쓴다. 높임말을 섞지 않는다.
- 각 장은 그 장에서 무엇을 말할지 알리는 한두 문장으로 시작한다. 바로 표부터 시작하지 않는다.
- 표를 넣었으면 표가 보여 주는 것을 문장으로 해석한다. 표만 두고 넘어가지 않는다.
- 단정과 추정을 구분한다. 근거가 모델 출력이면 "모델은 ~로 예측했다", 문헌 사실이면 "문헌에 ~가 보고되어 있다", 작성자의 판단이면 "~로 판단한다"로 쓴다.
- 과장을 쓰지 않는다. "완벽한", "획기적인", "매우 우수한" 같은 표현을 피하고 숫자와 조건으로 말한다.
- **자평을 쓰지 않는다.** "체계적이다", "신뢰도가 높다", "모범적이다", "앙상블이라 믿을 만하다" 같은 문장은 보고서를 약하게 만든다. 특히 8장에 들어가면 검증에서 되돌려진다.
- 같은 문장을 장마다 되풀이하지 않는다. 한계 문구는 8장에 모은다.
- 다른 장을 가리키는 연결 문장("다음 장에서는", "앞서 살펴본 바와 같이")을 쓰지 않는다. 장은 따로 생성되므로 그런 문장은 어긋난다.

## 모든 장에 적용되는 사실 규칙

- 소프트웨어가 돌아갔다는 것과 화학적으로 맞다는 것은 다르다.
- 계산으로 찾은 경로는 실험으로 검증된 합성법이 아니다. 문헌에 같은 반응이 보고되어 있는지는 별개 문제이며, 확인하지 않았다면 확인하지 않았다고 적는다.
- 점수는 확률이 아니라 순위를 매기는 숫자다. 수율도 성공 가능성도 아니다.
- 두 모델의 숫자가 가까웠다는 것은 두 모델이 맞다는 뜻이 아니다. 같은 편향을 공유했을 수도 있다.
- 모델 점수를 합성 성공 확률이나 실험 수율로 해석하지 않는다. 전체 수율은 모든 단계의 적용 가능한 수율 근거가 있을 때만 계산하며 그 가정을 명시한다.
- 이 보고서의 어떤 수치도 실험으로 확인되지 않았다.

## 필수 원본 저장소

9장에 이 표를 그대로 옮긴다. 과제 조건이다.

| 역할 | 프로젝트 | 원본 |
|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 (보조) | SynthEx (`submission`) | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 수율 | rxn_yields | https://github.com/rxn4chemistry/rxn_yields |
| 반응 지문 + 별도 수율 회귀기 | DRFP | https://github.com/reymond-group/drfp |

추가 분석에 쓰는 도구는 다음과 같다. 예측 모델이 아니라 계산·조회 도구이므로 위 표와 구분한다.

| 역할 | 도구 | 원본 |
|---|---|---|
| 반쪽 경험적 양자 계산 (PM6 전하) | MOPAC | https://github.com/openmopac/mopac |
| 물성 추정 (녹는점·끓는점, MPBPWIN) | EPA EPI Suite | https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface |
| 실측 물성 조회 | PubChem | https://pubchem.ncbi.nlm.nih.gov |
| 3차원 구조 생성·노출 면적 | RDKit | https://github.com/rdkit/rdkit |

EPI Suite 데스크톱판은 GUI 전용이라 스크립트로 호출할 수 없다. `scripts/episuite_properties.py`는 EPA가 운영하는 같은 EPI Suite 서비스(`https://episuite.dev/api`)를 쓰며, 보고서에는 사용한 모듈과 버전(예: MPBPWIN v1.44)을 적는다.

ASKCOS의 공식 제공 위치는 GitLab이다. 이를 GitHub 주소로 바꾸거나 QUARC를 같은 모델로 표기하지 않는다. Solar 공식 API 문서: https://console.upstage.ai/api/chat

## 완료 점검

답변은 이 점검 항목만으로 쓴다. 보고서 본문을 여기에 옮겨 적지 않는다. 하나라도 확인하지 못했으면 못 했다고 적는다.

- **제출물 docx의 경로.** 파일이 실제로 생겼는지 확인한 뒤 적는다. 만들지 못했으면 그 사실과 이유를 가장 먼저 적는다. 중간 파일 `.md`와 장별 원문 폴더의 경로도 함께 적는다
- 생성한 장의 수와, 다시 생성한 장이 있으면 그 번호
- 보고서를 쓴 모델. 네가 직접 썼다면 너의 모델 ID를 적는다. API로 불렀다면 응답에 적힌 모델 ID와 `reasoning_effort`·`max_tokens`를 적는다
- `check_numbers.py` 결과: 지적 건수와 종류. 지적이 있었으면 docx 맨 앞에 경고 절이 붙었다는 것도 적는다
- docx 안에 그림이 아홉 장 들어갔는지
- 실행하지 않은 모델과 그 이유
- docx로 변환했을 때 20장 이하인지
