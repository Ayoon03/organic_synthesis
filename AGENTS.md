# 이 저장소를 연 에이전트가 할 일

보고서를 써 달라는 요청을 받았다면, 아래 명령 **하나**를 반복하는 것이 전부다.

```
python scripts/report.py
```

이 명령이 "지금 몇 장을 써서 어느 파일에 저장하라"를 한 번에 하나씩 알려준다. 너는 그 파일 하나를 쓰고 같은 명령을 다시 돌린다. 아홉 번 반복하면 스크립트가 조립·검증·docx 생성까지 알아서 끝낸다.

## 반드시 지킬 것

- **보고서를 채팅창에 쓰지 않는다.** 산출물은 파일이다. 장은 `report.py`가 지정한 `.md` 파일로, 최종 보고서는 `results/report/vortioxetine-report-r1.docx`로 나와야 한다. 채팅창에는 진행 상황만 한두 줄 적는다.
- **저장소를 설명하지 않는다.** 이 저장소의 구성, 목적, 사용 모델 목록, 커밋 수, 폴더 구조를 요약하는 것은 보고서가 아니다. 요청은 보티옥세틴 합성 보고서이지 저장소 소개가 아니다.
- **README를 요약해서 답을 대신하지 않는다.** 이 파일을 읽었다면 바로 위 명령을 실행한다.
- 보고서 본문은 **Solar Pro 4**가 쓴다. 다른 모델이면 최종 보고서를 대신 쓰지 말고 근거와 skill을 Solar Pro 4에 넘긴다.

## 처음 한 번만

```
pip install python-docx
```

`python-docx`가 없으면 markdown까지만 나오고 docx가 안 나온다.

## 더 자세한 규칙

[skill/solar-synthesis-report/SKILL.md](skill/solar-synthesis-report/SKILL.md)에 있다. 장별 지시와 쓸 수 있는 수치는 `skill/solar-synthesis-report/references/outline.json`과 `references/evidence-bundle.json`이 가지고 있다. 다만 위 명령이 필요한 내용을 그때그때 꺼내 주므로, 이 두 파일을 통째로 읽을 필요는 없다.
