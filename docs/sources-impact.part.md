## 이 파일들이 없으면 무엇이 안 되는가

받는 주소와 해시만으로는 "안 받으면 어디까지 돌아가는지"를 알 수 없다. 재현하는 사람이 어디서
막히는지 먼저 적는다.

| 빠진 것 | 그러면 무슨 일이 생기는가 | 영향을 받는 결과 |
|---|---|---|
| `zinc_stock.hdf5` (663 MB) | AiZynthFinder는 돌아가지만 전구체가 재고에 있는지 판정하지 못한다. 경로가 "풀렸다"는 판정이 전부 사라져 775개 경로 중 355개라는 숫자가 나오지 않는다 | `results/vortioxetine-routes*.json`, 보고서 2장과 6장의 제외 기준 |
| `uspto_model.onnx` (91.5 MB) 등 AiZynth 정책 모델 3종 | 경로 탐색 자체가 시작되지 않는다. 설치 스크립트가 모델 파일 없음으로 멈춘다 | 보고서 2장 전체 |
| `uspto_templates.csv.gz`, `uspto_ringbreaker_templates.csv.gz` | 정책이 고른 템플릿 번호를 반응식으로 풀어내지 못해, 탐색은 되어도 경로를 읽을 수 없다 | 경로 요약본의 `reaction_templates` |
| ASKCOS 가중치 `weights.h5` (154.8 MB)와 `*_dict.pickle` 5종 | ASKCOS context_recommender v1이 뜨지 않는다. 조건 후보 9건과 추천 온도가 통째로 없어지고, 추천 온도를 실측 물성과 대조하는 추가 분석도 대상이 사라진다 | `results/vortioxetine-context-step*.json`, `results/extra-analysis/state-analysis.*` |
| `ehs_solvent_scores.csv` | 용매의 환경·보건·안전 점수 칸이 비어 나온다. 조건 후보는 그대로 나온다 | 조건 표의 EHS 열만 |
| Parrot 체크포인트 `pytorch_model.bin` (40.2 MB), `USPTO_condition_alldata_idx.pkl` | Parrot이 돌지 않는다. 1단계에서 구리 촉매를 제시한 유일한 모델이 빠지므로, 두 조건 모델을 나란히 비교하는 서술이 성립하지 않는다 | `results/vortioxetine-parrot-*.json`, 보고서 3장의 모델 비교 |
| rxn_yields 체크포인트 `pytorch_model.bin` 2종 (각 26.7 MB) | 2단계 수율 예측값 3개(I·Br·Cl)와 표기 민감도 30회 실험이 모두 없어진다. 수율 장에 DRFP 값만 남아 두 모델을 대조할 수 없다 | `results/vortioxetine-yield-rxnyields-bh-v2.json`, 보고서 4장 |
| `buchwald-hartwig-xgb-model.json` (43.9 MB) | DRFP 회귀기가 없어 수율 예측이 rxn_yields 한쪽만 남는다. 성분 순서 민감도 대조도 못 한다 | `results/vortioxetine-yield-drfp*.json` |
| MOPAC 23.2.6 본체 | PM6 전하 계산을 할 수 없다. 보고서 5장의 전자적 설명이 빠지고 입체 지표만 남는다. **추정으로 메우지 않고 미실행으로 적는 것이 맞다** | `results/extra-analysis/mopac-pm6-charges.*` |
| EPI Suite 4.11 본체 | 데스크톱판이 없어도 `scripts/episuite_properties.py`는 EPA가 운영하는 같은 서비스를 호출하므로 추정값은 나온다. 네트워크가 막힌 환경에서만 막힌다 | `results/extra-analysis/substance-properties-episuite.json` |
| Gemini API 키 | SynthEx가 실제 계획을 생성하지 못한다. 키를 받아 2026-12-17에 실행을 완료했다. 다만 무료 등급에서는 저장소 기본 모델 `gemini-3.1-pro-preview`의 할당량이 0이라 `gemini-3.1-flash-lite`로 교체해야 했다 | `results/synthex-vortioxetine/run-attempts.json` |
| `UPSTAGE_API_KEY` | 보고서 자체가 생성되지 않는다. `run_report_pipeline.py`는 전송 없이 요청 자료만 만든다. 콘솔에서 손으로 돌리는 절차는 `docs/SOLAR-CONSOLE.ko.md`에 있다 | `results/report/` |

모델 가중치가 없는 상태에서 "보고서 비슷한 글"이 나오는 것이 가장 위험한 실패 방식이다. 근거
JSON이 없으면 보고서를 쓰지 않는다는 규칙을 `SKILL.md`에 못박아 두었다.

