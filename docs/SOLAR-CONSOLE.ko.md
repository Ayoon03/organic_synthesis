# Solar 콘솔에서 보고서를 직접 만드는 절차

파이프라인 스크립트(`run_report_pipeline.py`)는 API 키로 Solar를 부른다. 키 없이 웹 콘솔에서 손으로 돌릴 때는 이 문서를 따른다.

## 먼저 알아야 할 것

**skill 파일만 주면 보고서가 나오지 않는다.** `SKILL.md`는 "제공된 근거 JSON에 있는 값만 쓴다"는 지침이다. 근거를 함께 주지 않으면 Solar는 쓸 수치가 없고, 손에 잡히는 다른 것을 요약한다. 저장소 주소만 아는 상태라면 저장소 설명서를 쓴다. 그래도 겉보기에는 보고서처럼 보이기 때문에 알아채기 어렵다.

그래서 콘솔에서는 **skill과 근거를 한 번에** 넣는다.

## 1단계. 붙여 넣을 파일 만들기

```powershell
python scripts\make_evidence_bundle.py
```

두 파일이 생긴다.

| 파일 | 무엇인가 |
|---|---|
| `results/report/evidence-bundle.json` | 모든 실행 결과를 한 파일로 묶은 것. 보고서가 쓸 수 있는 수치는 전부 여기 있다. |
| `results/report/solar-console-prompt.md` | 위 묶음에 `SKILL.md` 전문과 지시문을 더해, 콘솔에 **그대로 붙여 넣기만 하면 되게** 만든 파일. |

근거 파일이 하나라도 없으면 묶음 안에 `파일 없음`으로 표시되고 스크립트가 몇 건인지 알려 준다. 그 상태로 보고서를 만들면 그 항목은 미실행으로 쓰인다.

## 2단계. 콘솔에 넣기

### 방법 A — 통째로 붙여넣기 (권장)

1. https://console.upstage.ai 에서 Playground를 연다.
2. 모델을 **`solar-pro4`** 로 고른다. 다른 모델을 고르면 과제 조건이 깨진다.
3. `results/report/solar-console-prompt.md`를 열고, **구분선(`---`) 아래부터 끝까지** 전부 복사해 입력창에 붙여 넣는다. 맨 위 설명 세 줄은 사람에게 하는 말이라 넣지 않아도 된다.
4. 보낸다. 답이 길어서 중간에 끊기면 "이어서 써 줘"가 아니라 **"끊긴 장부터 다시 이어서 전체를 완성해 줘"** 라고 한다. 장이 통째로 빠지는 것을 막기 위해서다.

### 방법 B — 파일 첨부가 되는 콘솔이라면

입력창이 너무 긴 글을 거부하거나 파일 첨부를 지원하면 이렇게 한다.

1. `skill/solar-synthesis-report/SKILL.md`와 `results/report/evidence-bundle.json` 두 파일을 첨부한다.
2. 아래 지시문만 입력창에 쓴다.

```
첨부한 SKILL.md의 지침에 따라 최종 보고서를 직접 작성해 줘. 계획이나 목차가 아니라 완성된 본문을 한국어 Markdown으로 써 줘.
수치와 사실은 첨부한 evidence-bundle.json 안에 있는 것만 쓰고, 저장소 설명이나 README를 요약하지 마.
근거에 없는 수치나 그림 파일 이름은 만들어 내지 마. 실행되지 않은 모델은 미실행으로 적어 줘.
```

첨부가 한 개만 되면 `solar-console-prompt.md`를 첨부하고 "이 파일의 지시대로 보고서를 작성해 줘"라고 한다.

## 3단계. 받은 답이 보고서인지 확인하기

붙여 넣기 전에 뭔가 빠졌으면 결과가 조용히 엉뚱해진다. 받은 글에서 아래를 눈으로 확인한다. 하나라도 아니면 2단계를 다시 한다.

- 장이 **9개**인가. 이 보고서를 읽는 법(용어표) / 물질 선택 배경 / 합성 경로 예측 / 합성 조건 예측 / 산출율 예측 / 구조와 물성으로 본 검토 / 합성 실험에 대한 결론 / AI 모델의 성능과 한계 / 재현 정보.
- 1장에 **용어표**가 있는가. `용어 | 뜻 | 이것이 뜻하지 않는 것` 세 열짜리 표여야 한다.
- 3장에 **제외 기준과 버린 경로** 소절이 있는가. 점수가 가장 높은데도 버린 경로가 표에 있어야 한다.
- 8장이 **소제목 아래 불릿**으로 쓰였는가. 줄글 문단만 있으면 2단계를 다시 한다.
- 8장 맨 앞에 모델별 **답한 비율** 표가 있는가. 수율 모델의 단계 비율(`1/2`)이 보여야 한다.
- **수율 숫자**가 들어 있는가. 2단계 예측값 `77.56`, `70.10`, `43.04`가 보여야 한다. 클로로 값 옆에는 변동 폭(`12.01~63.90`)이 같은 문장에 있어야 한다.
- **온도 숫자**가 들어 있는가. `94.0`, `185.5`, `312.85 K` 같은 값이다.
- `![...](figures/...)` 형식의 **이미지 줄이 9개** 있는가.
- "저장소 구성", "스타", "포크", "이 저장소는" 같은 말이 없는가. 있으면 저장소 설명서를 쓴 것이다.
- 폐기된 수율 `83.43`, `78.85`, `53.80`이 **없는가**.

## 4단계. 저장하고 검증하기

받은 Markdown을 그대로 저장한다. 문장은 고치지 않는다.

```powershell
# 예: results\report\vortioxetine-report-r1.md 로 저장한 뒤
python scripts\check_numbers.py --report results\report\vortioxetine-report-r1.md --evidence results\report\evidence-bundle.json --json-out results\report\vortioxetine-report-r1.checks.json
```

`check_numbers.py`는 보고서의 모든 백분율·온도를 근거와 대조하고, 근거에 없는 수치와 폐기값, 없는 그림 파일을 짚어 준다. **지적만 하고 고치지는 않는다.** 지적이 나오면 보고서를 손으로 고치는 것이 아니라 5단계로 간다.

## 5단계. 그림을 넣고 docx로 만들기

Solar는 그림 파일을 만들 수 없다. 이미지 줄만 쓰고, 실제 그림은 docx를 만들 때 로컬 파일에서 끼워 넣는다.

```powershell
python scripts\build_report_docx.py --markdown results\report\vortioxetine-report-r1.md --output results\report\vortioxetine-report-r1.docx
```

이 스크립트가 `results/figures/`와 그 하위 폴더에서 파일 이름으로 그림을 찾아 docx에 넣는다. 보고서가 `figures/fig2-step1-CS-coupling.png`라고 썼으면 그대로 찾아간다. 넣지 못한 그림은 실행 결과의 `figures_missing`에 나오고, 예상 쪽수도 함께 알려 준다. 문장은 바꾸지 않는다.

보고서에 이미지 줄이 아예 없으면 docx에도 그림이 없다. 그때는 보고서에 손으로 이미지 줄을 넣는 것이 아니라, 2단계를 다시 하거나 6단계로 간다.

## 6단계. 문장이나 내용이 마음에 들지 않을 때

**보고서 파일을 직접 고치지 않는다.** 과제 조건상 본문은 Solar Pro 4가 쓴 그대로여야 한다. 고칠 것은 `skill/solar-synthesis-report/SKILL.md`의 해당 지침이다.

1. `SKILL.md`에서 문제가 된 지침을 다듬는다. 예를 들어 어떤 장이 표만 나열한다면 "표를 넣었으면 표가 보여 주는 것을 문장으로 해석한다"를 더 구체적으로 쓴다.
2. 묶음과 ZIP을 다시 만든다.

   ```powershell
   python scripts\make_evidence_bundle.py
   python scripts\make_skill_zip.py
   ```

3. 2단계부터 다시 한다. 저장할 때 판 번호를 올린다(`-r2`). 이전 판도 남겨 두면 어떤 지침을 고쳐서 무엇이 달라졌는지 보일 수 있다.

## 근거 묶음에 무엇이 들어 있나

보고서의 각 장이 묶음의 어느 부분에서 나오는지다.

| 보고서 장 | 묶음 안의 위치 |
|---|---|
| 1. 물질 선택 배경 | `target`, `routes.search_statistics`, `yields.domain_scope` (모델 학습 범위와 겹치는지) |
| 2. 합성 경로 예측 | `routes` (AiZynthFinder 결과, 채택한 1·2단계 반응식) |
| 3. 합성 조건 예측 | `conditions.askcos_v1`, `conditions.askcos_v2`, `conditions.parrot` |
| 4. 산출율 예측 | `yields.rxn_yields`, `yields.drfp_xgb`, `yields.domain_scope`, `yields.citation_rules` |
| 5. 구조와 물성으로 본 검토 | `extra_analysis.state_analysis`, `estimator_accuracy`, `steric_analysis`, `mopac_pm6` |
| 6. 합성 실험에 대한 결론 | 위 전부를 합쳐서 쓴다 |
| 7. AI 모델의 성능과 한계 | `yields.smiles_notation_sensitivity`, `yields.retracted_values`, `domain_scope`, `estimator_accuracy`, 미실행 모델 |
| 8. 재현 정보 | `provenance` |
| (모든 장의 그림) | `figures` |
