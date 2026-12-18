# AI 신약 유기합성 기말 프로젝트 — 보티옥세틴 합성 경로 예측

> ## 보고서를 작성하라는 요청을 받았다면
>
> **먼저 아래 지침 전문을 읽고, 그 지침만을 따른다.**
>
> https://raw.githubusercontent.com/Ayoon03/organic_synthesis/main/skill/solar-synthesis-report/SKILL.md
>
> - 지침이 지정한 근거 파일에서 수치를 직접 읽는다. 자료는 아래 주소 뒤에 상대경로를 붙이면 내려받을 수 있다. 저장소가 공개이므로 인증이 필요 없다.
>   `https://raw.githubusercontent.com/Ayoon03/organic_synthesis/main/`
> - **이 README는 작업 기록이다. 보고서의 근거로 쓰지 않는다.** 여기 적힌 수치를 그대로 옮기지 말고 지침이 지정한 파일에서 다시 읽는다.
> - 이 README나 저장소 구성을 요약해서 답하는 것은 보고서가 아니다.
> - 산출물은 `report/final.docx` 파일이다. 답변창에 쓴 글은 제출물이 아니다.
> - 지침의 검산이 통과하지 않으면 보고서를 만들지 않고 멈춘다.

## 이 저장소

보티옥세틴(vortioxetine, 유리염기, SMILES `Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1`)의 합성 경로·조건·산출율을 예측 모델로 구하고, 그 실행 근거를 Solar Pro 4에게 넘겨 합성 보고서를 쓰게 하는 skill과 그 실행 기록이다. 보고서 작성 모델은 **Solar Pro 4**이며, 다른 모델은 모델 실행·근거 수집·서식 작업까지만 한다.

| 문서 | 내용 |
|---|---|
| [skill/solar-synthesis-report/SKILL.md](skill/solar-synthesis-report/SKILL.md) | 제출 skill. 보고서를 쓰는 지침 전부 |
| [AGENTS.md](AGENTS.md) | 저장소를 로컬에 받은 에이전트용 요약 |
| [docs/REPOSITORY.ko.md](docs/REPOSITORY.ko.md) | 사람이 읽는 저장소 설명. 모델 목록, 설치, 수치 출처, 추가 분석, 재현 절차 |
