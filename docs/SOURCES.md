# 원본 출처와 해시

이 저장소에는 코드와 실행 결과만 올린다. 모델 가중치와 재고 데이터베이스는 합쳐서 1 GB가 넘어 올리지 않았다. 아래 표의 출처에서 받은 뒤 sha256으로 같은 파일인지 확인하면 된다.

검증 시각: `2026-11-11T05:43:07.148899+00:00`  
환경: Windows CPU; ASKCOS in WSL Ubuntu Docker


## 모델 저장소와 고정 커밋

| 모델 | 원본 | 커밋 | 이번 과제 실행 상태 |
|---|---|---|---|
| AiZynthFinder | https://github.com/MolecularAI/aizynthfinder | `21ff546d5f22` | 실제 추론 성공 |
| SynthEx | https://github.com/schwallergroup/synthex/tree/submission | `e4ff392ef0e9` | 오프라인 replay만 성공, 실제 생성은 API 키 필요 |
| ASKCOS context_recommender v1 | https://gitlab.com/mlpds_mit/askcosv2/context_recommender | `d3422bf7681d` | 실제 추론 성공 |
| Parrot | https://github.com/wangxr0526/Parrot | `0fb2325567e2` | 실제 추론 성공 |
| rxn_yields | https://github.com/rxn4chemistry/rxn_yields | `d9e6b87ce1b8` | 실제 추론 성공 |
| DRFP + XGBoost | https://github.com/reymond-group/drfp | `f3b713446a3c` | 실제 추론 성공 |

각 커밋에서 실제로 받은 소스·가중치 파일 목록과 Git blob 해시는 실행 환경의 `source-manifests/` 아래에 있다.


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

- SynthEx live requires external LLM credentials; replay is not real synthesis prediction.
- Solar Pro 4 report execution has not been performed. Skill work stopped at user request.
- CPU inference adapters verified; legacy training dependency metadata can produce pip-check warnings; see START-HERE.ko.md.

## 올리지 않는 것

- API 키. `UPSTAGE_API_KEY`와 `GEMINI_API_KEY`는 환경변수로만 전달하며 어떤 파일에도 저장하지 않는다.
- 모델별 가상환경(`envs/`), 저장소 체크아웃(`repos/`), 휠 캐시(`wheelhouse/`).
- `Parrot-USPTO.zip` 같은 배포 아카이브.
