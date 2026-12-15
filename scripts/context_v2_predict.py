"""Drive the real ASKCOS v2 /api/v2/condition/FP endpoint over loopback HTTP.

Starts uvicorn inside the container and POSTs to it with the standard library,
so no extra packages are needed and the genuine FastAPI route is exercised.
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('TF_NUM_INTRAOP_THREADS','2')
os.environ.setdefault('TF_NUM_INTEROP_THREADS','2')
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
root=Path(__file__).resolve().parents[1]
repo=root/'repos/context_recommender'
os.chdir(repo)
requests_in=[json.loads(Path(p).read_text(encoding='utf-8-sig')) for p in sys.argv[1::2]]
outputs=sys.argv[2::2]
PORT='8111'
log=open('/tmp/uvicorn.log','wb')
proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',PORT],
                      stdout=log,stderr=subprocess.STDOUT,cwd=str(repo))
def wait_ready(timeout=1200):
    start=time.time()
    while time.time()-start<timeout:
        if proc.poll() is not None:
            raise SystemExit('uvicorn exited early:\n'+open('/tmp/uvicorn.log').read()[-3000:])
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health',timeout=5) as r:
                if r.status==200: return
        except Exception:
            time.sleep(3)
    raise SystemExit('uvicorn did not become ready:\n'+open('/tmp/uvicorn.log').read()[-3000:])
try:
    wait_ready()
    print('service ready',flush=True)
    for req,outp in zip(requests_in,outputs):
        body={"smiles":req['reaction_smiles'],"reagents":[],"n_conditions":req.get('top_k',3)}
        data=json.dumps(body).encode()
        rq=urllib.request.Request(f'http://127.0.0.1:{PORT}/api/v2/condition/FP',data=data,
                                  headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(rq,timeout=1800) as r:
                payload=json.loads(r.read().decode()); status=r.status
        except urllib.error.HTTPError as e:
            raise SystemExit(f'endpoint returned {e.code}: {e.read().decode()[:1500]}')
        result={'model':'ASKCOS context_recommender v2 (FP)',
         'repository':'https://gitlab.com/mlpds_mit/askcosv2/context_recommender',
         'endpoint':'POST /api/v2/condition/FP','http_status':status,'request_body':body,
         'reaction_smiles':req['reaction_smiles'],'response':payload,
         'temperature_unit':'kelvin',
         'temperature_unit_evidence':'recommender.predict_temperature returns float(y_pred[0][0] * 273.15); endpoint code annotates it "# Kelvin"',
         'note':'Model predictions; not measured experimental conditions.'}
        o=Path(outp); o.parent.mkdir(parents=True,exist_ok=True)
        o.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(f'PASS {req["reaction_smiles"][:50]} -> {len(payload)} conditions',flush=True)
finally:
    proc.terminate()
    try: proc.wait(timeout=20)
    except Exception: proc.kill()
