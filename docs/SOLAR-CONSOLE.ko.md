# Solar 콘솔에서 보고서를 직접 만드는 절차 (보조 수단)

**기본 경로가 아니다.** 에이전트 환경에서는 Solar가 저장소를 읽고 장별 생성부터 docx까지 스스로 한다. 그 절차는 `skill/solar-synthesis-report/SKILL.md`의 "절차 — 네가 할 일"에 있고, 사람은 링크와 한 줄만 주면 된다.

이 문서는 **에이전트가 없을 때**를 위한 길이다. 파일을 읽고 쓸 수 없는 웹 콘솔 채팅창뿐이라면, 사람이 장별로 붙여 넣고 조립·검증·docx를 손으로 돌린다.

## 먼저 알아야 할 것

보고서는 아홉 장이고 **한 장씩 따로 생성한다.** 한 번에 아홉 장을 요구하면 뒤쪽 지시가 지켜지지 않는다. 2026-12-17 생성본이 그 실패였다. 장 구성이 바뀌고, 확정 수율이 하나도 안 들어가고, 그림이 한 장도 docx에 박히지 않았다.

그래서 붙여넣기를 **아홉 번** 한다. 한 번에 넣는 양은 가장 큰 장도 4만 자 아래이고, 각 프롬프트 안에 그 장의 지시와 그 장이 쓸 근거가 모두 들어 있다.

## 1단계. 붙여 넣을 파일 만들기

```powershell
python scripts\make_evidence_bundle.py
```

나오는 것.

| 파일 | 무엇인가 |
|---|---|
| `results/report/console/ch1..ch9*.md` | 콘솔에 장마다 하나씩 붙여 넣을 프롬프트. 지시와 근거가 함께 들어 있다 |
| `results/report/evidence-bundle.json` | 모든 실행 결과를 묶은 것. 검증 단계에서 쓴다 |
| `skill/solar-synthesis-report/references/evidence-bundle.json` | 위와 같은 내용. skill에 동봉된다 |

근거 파일이 하나라도 없으면 묶음 안에 `파일 없음`으로 표시되고 스크립트가 몇 건인지 알려 준다.

## 2단계. 콘솔 설정

1. https://console.upstage.ai 에서 Playground를 연다.
2. 모델을 **`solar-pro4`** 로 고른다. 다른 모델을 고르면 과제 조건이 깨진다.
3. reasoning effort를 **`max`**, 최대 출력 토큰을 **32768 이상**으로 둔다. 이 값을 맞추지 않으면 API로 만든 보고서와 다른 글이 나온다.

## 3단계. 장마다 한 번씩 붙여 넣기

`results/report/console/` 폴더의 파일을 번호순으로 하나씩 연다.

1. 파일 전체를 복사해 입력창에 붙여 넣고 보낸다.
2. 답으로 그 장의 Markdown이 온다. **그대로** `results/report/r<판번호>-chapters/ch<번호>-<이름>.md`에 저장한다. 파일 이름은 콘솔 프롬프트 파일과 같게 둔다(`.prompt` 없이). 조립 스크립트가 `ch<번호>-` 앞부분으로 찾는다.
3. 다음 장으로 넘어간다. **대화를 이어서 하지 말고 새 대화로 시작한다.** 장끼리 독립적으로 쓰는 것이 설계다. 앞 장이 대화에 남아 있으면 모델이 거기 있는 숫자를 끌어다 쓴다.

아홉 장을 다 모을 때까지 반복한다. 한 장이 마음에 들지 않으면 **그 장만** 다시 받으면 된다.

아홉 번을 다 하기 전에 결과를 먼저 보고 싶으면, 한 장만 저장한 상태에서 `--allow-partial`을 붙여 돌린다. 받은 장은 제대로 들어가고 나머지는 빈 자리로 남은 docx가 나오므로, 문체와 그림 배치를 미리 볼 수 있다.

```powershell
python scripts\run_report_pipeline.py --revision 2 --skip-generate --allow-partial
```

받은 답에서 눈으로 볼 것.

- 지정된 장 제목으로 시작하는가. 다른 장까지 쓰지 않았는가.
- 이미지 줄(`![...]`)을 쓰지 않았는가. 그림은 조립 단계에서 들어가므로 Solar가 쓰면 안 된다.
- "저장소 구성", "주요 디렉토리", "이 저장소는" 같은 말이 없는가. 있으면 근거가 아니라 저장소를 요약한 것이다.
- 폐기된 수율 `83.43`, `78.85`, `53.80`이 없는가.

## 4단계. 조립하기

```powershell
python scripts\assemble_report.py --chapters results\report\r<판번호>-chapters --output results\report\vortioxetine-report-r<판번호>.md
```

장을 순서대로 잇고, 제목과 목차를 붙이고, **그림 아홉 장을 넣는다.** 장이 하나라도 없으면 멈추고 어느 장인지 알려 준다.

그림은 Solar가 아니라 이 단계가 넣는다. Solar가 그림을 언급하지 않았어도 그림은 들어간다.

## 5단계. 검증하기

```powershell
python scripts\check_numbers.py --report results\report\vortioxetine-report-r<판번호>.md --evidence results\report\evidence-bundle.json --json-out results\report\vortioxetine-report-r<판번호>.checks.json
```

잡아내는 것.

- 근거에 없는 수치, 폐기값, 없는 그림 파일
- **장이 빠졌거나 너무 짧은 경우**
- 확정 수율 `77.56`, `70.10`, `43.04`가 없는 경우
- 그림이 아홉 장이 안 되는 경우
- 장별 필수 내용이 없는 경우 (예: 3장의 제외 기준, 5장의 적용 범위)
- 저장소 설명서 표지어, 8장의 자평

**지적만 하고 고치지는 않는다.** 지적이 나오면 보고서를 손으로 고치는 것이 아니라 7단계로 간다.

## 6단계. docx로 만들기

**검증을 통과하지 못해도 docx는 만든다.** 제출물이 docx인데 파일 자체가 안 나오면 무엇이 잘못됐는지 볼 수조차 없기 때문이다. 대신 지적이 있으면 문서 맨 앞에 "검증 미통과 — 제출 전에 확인할 것" 절이 들어간다. 그 절은 빌드 스크립트가 넣은 것이고 Solar가 쓴 본문이 아니며, **제출본에는 없어야 한다.** 지적을 해결하고 다시 생성하면 저절로 사라진다.

```powershell
python scripts\build_report_docx.py --markdown results\report\vortioxetine-report-r<판번호>.md --output results\report\vortioxetine-report-r<판번호>.docx
```

`results/figures/`와 그 하위 폴더에서 파일 이름으로 그림을 찾아 docx에 넣는다. 넣지 못한 그림은 실행 결과의 `figures_missing`에 나오고, 예상 쪽수도 함께 알려 준다. 문장은 바꾸지 않는다.

docx를 열어 **그림이 아홉 장 보이는지 눈으로 확인한다.** 이것이 가독성 배점에 직결된다.

## 7단계. 문장이나 내용이 마음에 들지 않을 때

**보고서 파일을 직접 고치지 않는다.** 과제 조건상 본문은 Solar Pro 4가 쓴 그대로여야 한다. 고칠 것은 둘 중 하나다.

1. **한 장이 문제라면** `skill/solar-synthesis-report/references/outline.json`에서 그 장의 `instruction`을 다듬는다. 예를 들어 어떤 장이 표만 나열한다면 "표를 넣었으면 표가 보여 주는 것을 문장으로 해석한다"를 더 구체적으로 쓴다. 그 다음 묶음을 다시 만들고(`python scripts\make_evidence_bundle.py`) **그 장만** 다시 받아 저장한 뒤 4단계부터 다시 한다.
2. **모든 장에 걸친 문제라면** `skill/solar-synthesis-report/SKILL.md`의 문체·사실 규칙을 다듬고, 묶음과 ZIP을 다시 만든 뒤 3단계부터 다시 한다.

   ```powershell
   python scripts\make_evidence_bundle.py
   python scripts\make_skill_zip.py
   ```

판 번호를 올려 저장하면(`-r2`) 어떤 지침을 고쳐서 무엇이 달라졌는지 대조할 수 있다.

## 장별로 무엇이 들어가는가

각 장이 받는 근거와 들어가는 그림은 `skill/solar-synthesis-report/references/outline.json`에 적혀 있다. 아래는 요약이다.

| 장 | 제목 | 주로 쓰는 근거 | 그림 |
|---|---|---|---|
| 1 | 이 보고서를 읽는 법 | 인용 규칙, 용어 | — |
| 2 | 물질 선택 배경 | 탐색 통계, 적용 범위 | 1장 |
| 3 | 합성 경로 예측 | AiZynthFinder, SynthEx 대조 | 4장 |
| 4 | 합성 조건 예측 | ASKCOS v1·v2, Parrot | — |
| 5 | 산출율 예측 | rxn_yields, DRFP, 표기 민감성 | 1장 |
| 6 | 구조와 물성으로 본 검토 | EPI Suite, 입체, MOPAC | 3장 |
| 7 | 합성 실험에 대한 결론 | 판단 지점 전부 | — |
| 8 | AI 모델의 성능과 한계 | 실패 사례, 실행 기록 | — |
| 9 | 재현 정보 | 설치 상태, 저장소 목록 | — |
