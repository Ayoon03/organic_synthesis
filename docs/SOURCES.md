# 원본 출처와 해시

이 저장소에는 코드와 실행 결과만 올린다. 모델 가중치와 재고 데이터베이스는 합쳐서 1 GB가 넘어 올리지 않았다. 아래 표의 출처에서 받은 뒤 sha256으로 같은 파일인지 확인하면 된다.

검증 시각: `2026-12-17`  
환경: Windows CPU; ASKCOS in WSL Ubuntu Docker

모델별 검증 시각은 각 models 항목의 verified_at에 있다. 증거 파일 sha256은 2026-12-17에 저장소에 커밋된 파일로 다시 계산했다. scripts/verify_installation_status.py가 대조한다.


## 모델 저장소와 고정 커밋

| 모델 | 원본 | 커밋 | 이번 과제 실행 상태 |
|---|---|---|---|
| AiZynthFinder | https://github.com/MolecularAI/aizynthfinder | `21ff546d5f22` | 실제 추론 성공 |
| SynthEx | https://github.com/schwallergroup/synthex/tree/submission | `e4ff392ef0e9` | 실제 생성 성공 (2026-12-17, run_id `f4461918bd074236`. 저장소 기본 모델 `gemini-3.1-pro-preview`는 무료 등급 할당량이 0이라 호출할 수 없어 `gemini-3.1-flash-lite`로 교체해 실행했다. 실패한 시도를 포함한 기록은 `results/synthex-vortioxetine/run-attempts.json`에 있다) |
| ASKCOS context_recommender v1 | https://gitlab.com/mlpds_mit/askcosv2/context_recommender | `d3422bf7681d` | 실제 추론 성공 |
| Parrot | https://github.com/wangxr0526/Parrot | `0fb2325567e2` | 실제 추론 성공 |
| rxn_yields | https://github.com/rxn4chemistry/rxn_yields | `d9e6b87ce1b8` | 실제 추론 성공 |
| DRFP + XGBoost | https://github.com/reymond-group/drfp | `f3b713446a3c` | 실제 추론 성공 |

각 커밋에서 실제로 받은 소스·가중치 파일 목록과 Git blob 해시는 실행 환경의 `source-manifests/` 아래에 있다.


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


## 커밋하지 않은 대용량 파일 (19개, 합계 1.08 GB)

| 파일 | 크기 | 출처 | sha256 |
|---|---|---|---|
| `zinc_stock.hdf5` | 663.2 MB | AiZynthFinder public-data | `99d39a6f807c3e815487500bafc2b4a9dc66a31af189e3b1776874fb0d4a188d` |
| `weights.h5` | 154.8 MB | ASKCOS context_recommender 가중치 | `35956b83e42748e229579dcedf9b485788f0b9b3076686868770cf247f610b6f` |
| `uspto_model.onnx` | 91.5 MB | AiZynthFinder public-data | `bd0a3cb74cd7068de474c8fb789a00a66bc42c75636d66510ccac585ebe928f8` |
| `buchwald-hartwig-xgb-model.json` | 43.9 MB | DRFP 저장소의 학습된 수율 회귀기 | `fb3180492262c0c331b59c64f605b9a2aefb7a219dbede18cc94fc7b942464b5` |
| `pytorch_model.bin` | 40.2 MB | Parrot 체크포인트 | `f226fcea2f9bbb510e9a2053991f50374fd3a2427391bdc0b4c7e0b59974f816` |
| `pytorch_model.bin` | 26.7 MB | rxn_yields 체크포인트 | `cb07ee751527301fcf9e1d15bf45b17301443875c3e384501cfb0471a24d2e0c` |
| `pytorch_model.bin` | 26.7 MB | rxn_yields 체크포인트 | `2931dab333037a120ec4ec4de9ea91a4cd27da5caf0173b16e8b224e1c982fbb` |
| `uspto_filter_model.onnx` | 16.8 MB | AiZynthFinder public-data | `ad29aa32bdfcbe37065045546493806cf04899c55386c438905d83fb14bb6320` |
| `uspto_ringbreaker_model.onnx` | 15.0 MB | AiZynthFinder public-data | `1bf0690352d9e9212d7dbe8b35649caf74f73ef0b30edefdfdac37fce38085be` |
| `uspto_templates.csv.gz` | 3.3 MB | AiZynthFinder public-data | `a4f1945e90cfa195538320833d68aed38f14e2fcc2f8afb5d958bc920edcafbe` |
| `uspto_ringbreaker_templates.csv.gz` | 0.4 MB | AiZynthFinder public-data | `5616a056454b10a2f044e69e027422128986856ebd958541a3bf9f837e3a0d14` |
| `r1_dict.pickle` | 91 kB | ASKCOS context_recommender 가중치 | `5d104f329e310d8669d2239212c01b850da6e11edc08106370e17e21752fe9b0` |
| `r2_dict.pickle` | 78 kB | ASKCOS context_recommender 가중치 | `7dbe4afe1536305583aa76907dcc390cf27a238836a978a3578d9d496e0393d3` |
| `c1_dict.pickle` | 38 kB | ASKCOS context_recommender 가중치 | `58826aab3a9afbc14416dbe73854f020e24bda15399ac5cf6e71e43cd212a49c` |
| `model.json` | 17 kB | ASKCOS context_recommender 가중치 | `7d8de232ead79f5612255c05d57035a4d457662f056c3004fcff0fc6ddbc425f` |
| `USPTO_condition_alldata_idx.pkl` | 10 kB | Parrot 체크포인트 | `aa8c4327b7a3729039cdba40e58ed51243a430f9f10aea67a2be552c0ce899f4` |
| `s1_dict.pickle` | 6 kB | ASKCOS context_recommender 가중치 | `6a76a5e8f068f3b8ddb1882a49fc8d88afee36eb11a3a56fa38b33b7efce080e` |
| `s2_dict.pickle` | 6 kB | ASKCOS context_recommender 가중치 | `7f0e012fde0ef995c1bd1fb06b4be83cbb4ef89810fbf648abf42c062dc5af00` |
| `ehs_solvent_scores.csv` | 5 kB | ASKCOS context_recommender 가중치 | `a9498cff0dca0c8099d33fe5517eb47d5f3b2501e98cdc86d432b6a2153fd313` |

내려받는 방법은 각 저장소의 안내를 따른다. AiZynthFinder의 public-data는 `download_public_data` 명령으로 받고, 나머지는 해당 저장소의 체크포인트 배포 위치에서 받는다. 설치 자동화는 실행 환경의 `install.ps1`에 있다.


## 설치 시 주의

- SynthEx live generation succeeded on 2026-12-17 using gemini-3.1-flash-lite; the repository default model has a free-tier quota of 0. See results/synthex-vortioxetine/run-attempts.json for all four attempts.
- Solar Pro 4 report generation has not been performed yet; it requires UPSTAGE_API_KEY. The submission skill itself is complete at skill/solar-synthesis-report.
- CPU inference adapters verified; legacy training dependency metadata can produce pip-check warnings; see START-HERE.ko.md.

## 올리지 않는 것

- API 키. `UPSTAGE_API_KEY`와 `GEMINI_API_KEY`는 환경변수로만 전달하며 어떤 파일에도 저장하지 않는다.
- 모델별 가상환경(`envs/`), 저장소 체크아웃(`repos/`), 휠 캐시(`wheelhouse/`).
- `Parrot-USPTO.zip` 같은 배포 아카이브.
