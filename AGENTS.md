# 이 저장소를 연 에이전트가 할 일

보고서를 써 달라는 요청을 받았다면, **먼저 아래 지침 전문을 읽고 그 지침만을 따른다.**

[skill/solar-synthesis-report/SKILL.md](skill/solar-synthesis-report/SKILL.md)

로컬에 저장소가 없으면 이 주소에서 읽는다.

```
https://raw.githubusercontent.com/Ayoon03/organic_synthesis/main/skill/solar-synthesis-report/SKILL.md
```

## 반드시 지킬 것

- **산출물은 `report/final.docx` 파일이다.** 답변창에 쓴 글은 제출물이 아니다.
- `report/final.docx`가 이미 있어도 읽어서 요약하지 않는다. 기존 파일은 덮어쓸 대상이지 근거가 아니며, 근거 묶음에서 새 보고서를 생성한다.
- **저장소를 설명하지 않는다.** 구성, 목적, 사용 모델 목록, 커밋 수, 폴더 구조를 정리하는 것은 보고서가 아니다.
- **`README.md`와 `docs/`는 근거가 아니다.** 수치는 `skill/solar-synthesis-report/references/evidence-bundle.json`에서 읽는다.
- 근거 파일을 읽을 수 없는 경우에는 지침 0절의 raw 주소를 사용한다. 파일을 만들 수 없는 환경은 반복 시도하지 말고 지침 0절의 대체 출력 경로 B를 따른다.
- 보고서 본문은 **Solar Pro 4**가 쓴다. 다른 모델이면 최종 보고서를 대신 쓰지 말고 근거와 지침을 Solar Pro 4에 넘긴다.

## 로컬에 저장소가 있다면

지침 0~6절을 손으로 밟는 대신 아래를 쓸 수 있다.

```
pip install python-docx
python scripts/report.py
```

명령이 "지금 몇 장을 써서 어느 파일에 저장하라"를 하나씩 알려준다. 아홉 번 반복하면 조립·검증·docx까지 끝난다.
