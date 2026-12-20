# 실행 및 재현

> **이 문서는 근거를 처음 만들 때의 안내다. 보고서를 다시 만드는 절차가 아니다.**
> 근거는 이미 `references/evidence-bundle.json`에 동봉되어 있으므로, 보고서를 쓰려고 아래 명령을 돌릴 필요는 없다.
> 보고서를 만드는 절차는 `SKILL.md`의 0~6절이고, 제출물은 `report/final.docx`다.
> **이 문서의 명령을 보고서 본문에 옮기지 않는다.** 보고서에는 어떤 실행 명령도 적지 않는다. `install.ps1`, `run-model.ps1`,
> `make_figures.py`, `UPSTAGE_API_KEY`, `run_report_pipeline.py`는 모델을 설치하고 예측을 처음 돌릴 때 쓰는 것이다.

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

## 추가 분석 실행

예측 모델이 답하지 않는 두 가지, 곧 추천 온도에서의 물질 상태와 반응 자리 선택성을 따로 확인한다. 여섯 스크립트가 순서대로 돈다.

```powershell
python scripts\collect_substance_properties.py
python scripts\episuite_properties.py
python scripts\state_analysis.py
python scripts\steric_analysis.py
python scripts\mopac_charges.py --mopac "$env:USERPROFILE\synthesis-models\tools\mopac-23.2.6\mopac-23.2.6-win\bin\mopac.exe"
python scripts\make_cpk_figures.py --write-sdf
```

앞의 둘은 인터넷이 필요하다. `collect_substance_properties.py`는 PubChem에서 실측 녹는점·끓는점을 받고, `episuite_properties.py`는 EPA가 운영하는 EPI Suite 서비스로 같은 물성을 추정한다. 둘 다 키가 필요 없다. `state_analysis.py`는 실측값을 먼저 쓰고 실측값이 없는 물질만 추정값으로 채우며, 추정값에는 추정기의 실제 오차를 함께 기록한다.

MOPAC은 https://github.com/openmopac/mopac 의 릴리스 zip을 풀어 쓴다. 설치 프로그램이 필요 없다. MOPAC이 없으면 `mopac_charges.py`를 건너뛰고 보고서에 전하 분석을 미실행으로 적는다. 추정으로 메우지 않는다.

EPI Suite 데스크톱판(4.11)은 GUI 전용이라 명령줄에서 부를 수 없다. 설치 프로그램이 관리자 권한을 요구하면 `msiexec /a <msi> /qn TARGETDIR=<폴더>`로 파일만 펼쳐 둘 수 있으나, 어느 쪽이든 스크립트는 웹 서비스를 쓴다.

`make_cpk_figures.py --write-sdf`는 CPK 그림과 함께 같은 구조의 SDF를 내보낸다. SDF는 Discovery Studio Visualizer에서 열어 보기 위한 것이고, 보고서에 들어가는 그림은 스크립트가 그린 PNG다. 화면 캡처를 쓰지 않는 이유는 그래야 저장소를 돌리는 것만으로 같은 그림이 다시 나오기 때문이다.

결과는 `results\extra-analysis\`와 `results\figures\cpk\`에 생기며, 보고서 생성 때 근거 목록에 포함된다.

교수에게는 skill ZIP과 설치 안내를 제공한다. 대형 가중치를 skill ZIP에 넣는 대신 원본 다운로드 주소·고정 커밋·로컬 해시를 제공한다. 로컬 파일 경로는 교수의 PC에서 자동으로 공유되지 않는다.

## API 키 없이 콘솔에서 돌릴 때

Solar 웹 콘솔에서 손으로 돌릴 수도 있다. 이때 **skill만 붙여 넣으면 보고서가 나오지 않는다.** 근거가 없으면 Solar는 쓸 수치가 없어 손에 잡히는 다른 것, 이를테면 저장소 설명을 요약한다. 결과가 보고서처럼 보여서 알아채기 어렵다.

근거를 한 파일로 묶어 함께 넣는다.

```powershell
python scripts\make_evidence_bundle.py
```

`results\report\solar-console-prompt.md`가 생기며, 그 안에 SKILL.md 전문과 모든 근거가 들어 있다. 콘솔에 그대로 붙여 넣으면 된다. 자세한 절차와 받은 답이 보고서인지 확인하는 방법은 `docs/SOLAR-CONSOLE.ko.md`에 있다.

## 보고서 생성 파이프라인 (보조 경로)

기본 경로는 에이전트가 `SKILL.md` 0~6절을 따라 직접 `report/final.docx`를 쓰는 것이다. API 키도 네트워크도 필요 없다.
로컬에 저장소가 있고 python을 돌릴 수 있다면 `python scripts/report.py`를 반복하는 것도 같은 결과를 낸다.

아래는 Upstage API로 Solar를 직접 호출할 때만 쓴다. 생성, 검증, docx 빌드를 한 번에 돌린다.

```powershell
$env:UPSTAGE_API_KEY = "<발급받은 키>"
python scripts\run_report_pipeline.py --revision 1
```

판별 작업 파일(`.md`, `.docx`, `.checks.json`, `.provenance.json`)은 `results\report\`에 생기고, 이 폴더는 커밋하지 않는다. 제출물은 `report\final.docx`다. 키가 없으면 전송 없이 요청 자료만 준비한다.

개별 실행:

```powershell
python scripts\make_figures.py --from-routes results\vortioxetine-routes.json --route-rank 1
python scripts\check_numbers.py --report <보고서.md> --evidence <근거 JSON...>
python scripts\build_report_docx.py --markdown <보고서.md> --output <보고서.docx>
```

`check_numbers.py`는 보고서가 쓴 자릿수 그대로 근거와 대조하므로, 근거에 없는 수치는 통과하지 못한다. 폐기된 예측값이 다시 등장하면 실패한다. 보고서가 참조한 그림 파일이 실제로 있는지도 확인한다.

`build_report_docx.py`는 Markdown의 제목, 문단, 목록, 표, 코드블록, 이미지를 docx 서식으로 옮긴다. 문장은 바꾸지 않는다.

## 보고서 문장을 고치는 절차

보고서 본문은 Solar Pro 4가 쓴 그대로여야 한다. 문체나 내용을 고칠 때는 보고서 파일이 아니라 `SKILL.md`의 지침을 고치고 판 번호를 올려 다시 생성한다. 어떤 지침을 왜 고쳤는지 함께 기록하면 재현 과정을 설명하기 쉽다.
