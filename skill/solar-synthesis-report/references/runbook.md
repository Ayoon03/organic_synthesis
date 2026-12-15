# 실행 및 재현

기본 폴더: Windows `%USERPROFILE%\synthesis-models`. 설치 안내와 검증 상태는 그 폴더의 `START-HERE.ko.md`, `installation-status.json`을 확인한다. 별도의 API 키가 없으면 SynthEx 실제 생성과 Solar API 보고서 작성은 실행할 수 없다.

PowerShell 예시(실제 실행 파일이 설치된 뒤 사용):

```powershell
cd $env:USERPROFILE\synthesis-models
.\run-model.ps1 -Model aizynthfinder -Smiles 'CC(=O)Oc1ccccc1C(=O)O' -Output results\aspirin-routes.json
.\run-model.ps1 -Model context -Smiles 'CC(=O)OC(C)=O.O=C(O)c1ccccc1O>>CC(=O)Oc1ccccc1C(=O)O' -Output results\aspirin-context.json
.\run-model.ps1 -Model parrot -Smiles 'CC(=O)OC(C)=O.O=C(O)c1ccccc1O>>CC(=O)Oc1ccccc1C(=O)O' -Output results\aspirin-parrot.json
.\run-model.ps1 -Model synthex-demo -Output results\synthex-offline-new
```

수율 입력에는 반응물, 촉매, 리간드, 첨가제 등 모델 학습에 포함된 정보를 가능한 한 제공한다. `rxn-yields`와 `drfp`도 같은 실행기의 `-Model`로 선택한다. 기본 체크포인트의 학습 범위 밖 반응은 예측 숫자가 출력되어도 검증된 수율로 보고하지 않는다.

SynthEx의 실제 실행은 `-Model synthex`와 목표 SMILES를 사용한다. `GEMINI_API_KEY`를 프로세스 환경에 설정하거나 SynthEx의 `.env`에 저장한다. 최종 보고서는 별도로 Solar Pro 4가 작성한다.

Solar API 호출 전 준비:

```powershell
.\envs\tools\Scripts\python.exe .\scripts\solar_report.py --target 'aspirin / CC(=O)Oc1ccccc1C(=O)O' --evidence results\aspirin-routes.json results\aspirin-context.json --output results\aspirin-report.md --prepare-only
```

`--prepare-only`를 제거하면 환경변수 `UPSTAGE_API_KEY`를 사용해 공식 Upstage API를 호출한다. 이때 이 skill, 원시 결과, 요청 물질을 Solar Pro 4에 전달한다. 응답 모델 ID, 요청 해시와 usage는 보고서 옆의 provenance JSON에 기록한다. 다른 작성 모델로 자동 전환하지 않는다.

교수에게는 skill ZIP과 설치 안내를 제공한다. 대형 가중치를 skill ZIP에 넣는 대신 원본 다운로드 주소·고정 커밋·로컬 해시를 제공한다. 로컬 파일 경로는 교수의 PC에서 자동으로 공유되지 않는다.
