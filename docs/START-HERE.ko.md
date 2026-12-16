# 합성 모델 실행 안내

확인일: 2026-11-11, SynthEx 실제 생성 추가 확인 2026-12-17. Windows CPU 환경. **6개 모델 모두 실제 추론 성공**.

| 모델 | 설치 위치/환경 | 검증 결과 |
|---|---|---|
| AiZynthFinder 4.4.1 | `C:\Users\LG\aizynthfinder` / 기존 `.venv` | 아스피린 실제 경로 생성 성공 |
| SynthEx `submission` | `C:\Users\LG\synthex` / 기존 `.venv` | 보티옥세틴 실제 경로 생성 성공 (`gemini-3.1-flash-lite`). 저장소 기본 모델은 무료 등급 할당량 0으로 호출 불가 |
| ASKCOS context_recommender v1 | `repos\context_recommender` / WSL Ubuntu Docker CPU 이미지 | 실제 반응 조건 후보 3개 반환 |
| Parrot USPTO Condition enhance | `repos\Parrot` / `envs\parrot` | 실제 반응 조건 후보 15개 반환 |
| rxn_yields Suzuki–Miyaura | `repos\rxn_yields` / `envs\rxn-yields` | 원본 체크포인트 실제 추론 및 정규화 역변환 성공 |
| DRFP + Buchwald–Hartwig XGBoost | `repos\drfp` / `envs\drfp` | 반응 지문 생성 및 원본 수율 회귀기 추론 성공 |

## 실행

PowerShell에서 아래처럼 실행한다. 기본 시스템 Python 대신 실행기가 각 모델의 전용 환경을 선택한다.

```powershell
cd C:\Users\LG\synthesis-models

# 합성 경로: 목표 물질의 SMILES
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model aizynthfinder -Smiles 'CC(=O)Oc1ccccc1C(=O)O'

# 합성 조건: 반응물>>생성물의 반응 SMILES
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model context -Smiles 'CC(=O)OC(C)=O.O=C(O)c1ccccc1O>>CC(=O)Oc1ccccc1C(=O)O'
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model parrot -Smiles 'CC(=O)OC(C)=O.O=C(O)c1ccccc1O>>CC(=O)Oc1ccccc1C(=O)O'

# 수율: 기본 제공 Suzuki–Miyaura 데이터의 예제 반응
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model rxn-yields

# DRFP 수율 회귀기의 간단한 실행 예제 (실험 조건을 완전히 기술한 입력은 아님)
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model drfp -Smiles 'Brc1ccccc1.Nc1ccccc1>>c1ccc(Nc2ccccc2)cc1'

# SynthEx 오프라인 설치 확인: 실제 AI 예측이 아닌 저장된 모의 응답 재생
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-model.ps1 -Model synthex-demo
```

결과는 `results` 아래에 저장된다. `-Output '원하는경로.json'`으로 지정할 수 있다. SynthEx의 Output은 JSON 파일 대신 실행 결과 폴더다. `rxn-yields`에 직접 반응을 넣을 때는 `-Smiles '반응물>시약>생성물'`을 추가한다.

SynthEx 실제 생성은 `C:\Users\LG\synthex\.env`의 `GEMINI_API_KEY`를 설정한 뒤 `-Model synthex -Smiles '목표 SMILES'`로 실행한다. 무료 등급 키에서는 저장소 기본 모델(`gemini-3.1-pro-preview`)의 할당량이 0이므로 `-Model`로 flash 계열을 지정해야 한다. 2026-12-17 보티옥세틴 실행은 `gemini-3.1-flash-lite`로 성공했다.

## 해석 및 재현 기록

- Parrot의 이번 USPTO 체크포인트는 촉매·용매·시약을 출력하며 온도는 출력하지 않는다. 점수는 수율이나 보정된 성공 확률이 아니다.
- rxn_yields는 Suzuki–Miyaura HTE, DRFP 회귀기는 Buchwald–Hartwig HTE 학습 범위다. 임의의 모든 합성 반응에 검증된 수율을 제공하는 범용 모델이 아니다. 예제 수치는 실행 확인용이다.
- DRFP는 원래 반응 지문 도구다. 원본 저장소의 학습된 XGBoost 회귀기까지 연결했다.
- rxn_yields의 학습 라벨은 0–1 비율이다. 원본 훈련 분할의 평균과 표본 표준편차로 역변환하고 100을 곱한 값을 `yield_percent_raw`로 저장한다.
- ASKCOS는 요청한 `context_recommender` v1이다. 기존 Demo의 QUARC와 별개다. 선택 모델의 v1 가중치는 완비되어 있으며, 선택 사항인 2.23GB v2 확장 모델은 설치 대상에서 제외했다.
- DRFP 0.3.6의 Windows 정수 overflow는 원본 최신 커밋의 수정 코드로 해결했다. 변경 출처는 `logs/runtime-fixes.json`에 기록했다.
- 구형 연구 코드의 패키지 메타데이터는 `pip check` 경고를 낼 수 있다. rxnfp/rxn_yields의 원래 학습용 의존성과 별도로 검증한 추론 환경을 사용한다. XGBoost 1.7.6 Windows wheel의 내부 태그는 cp39로 표기되어 있으나 현재 Python 3.11에서 DLL 로드와 실제 예측을 검증했다. ASKCOS 기존 CPU 이미지에서도 SciPy/NumPy 버전 경고가 있지만 v1 추론을 검증했다. 원본 학습 환경 전체의 재현까지 검증한 것은 아니다.
- `installation-status.json`: 모델별 실제 검증 결과, 경로, 커밋, 가중치 해시.
- `runtime-locks`: 현재 설치된 Python 패키지 버전. `source-manifests`: 고정 커밋의 소스·가중치 파일 목록과 Git blob 해시.
- `results/*-smoke.json`, `results/context-launcher.json`, `results/synthex-offline`: 실제 확인에 사용한 결과.
- 현재 PC의 실행기를 검증했다. 새 PC에 대한 `install.ps1` 전체 재설치는 별도 깨끗한 환경에서 검증하지 않았다.

## 원본 저장소

- https://github.com/MolecularAI/aizynthfinder
- https://github.com/schwallergroup/synthex/tree/submission
- https://gitlab.com/mlpds_mit/askcosv2/context_recommender
- https://github.com/wangxr0526/Parrot
- https://github.com/rxn4chemistry/rxn_yields
- https://github.com/reymond-group/drfp

요청에 따라 skill 제작·등록·제출 ZIP 작업은 진행하지 않고 모델 설치를 마무리했다. 기존 작성 중 초안은 설치 완료물로 배포하지 않았다.
