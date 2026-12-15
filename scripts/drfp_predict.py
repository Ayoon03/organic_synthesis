"""DRFP plus the repository's trained Buchwald-Hartwig XGBoost regressor."""
import argparse
import json
import numpy as np
from pathlib import Path
from drfp import DrfpEncoder
from rdkit import Chem
import xgboost as xgb

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--reaction',required=True)
parser.add_argument('--output',required=True)
args=parser.parse_args()
parts=args.reaction.split('>')
if len(parts)!=3 or not parts[0] or not parts[2]: raise ValueError('Expected reactants>reagents>products SMILES')
for side in parts:
 for smi in side.split('.'):
  if smi and Chem.MolFromSmiles(smi) is None: raise ValueError('Invalid SMILES: '+smi)
fp=DrfpEncoder.encode([args.reaction],n_folded_length=2048,radius=3,rings=True)
booster=xgb.Booster(params={'nthread':2})
booster.load_model(str(ROOT/'repos/drfp/models/buchwald-hartwig-xgb-model.json'))
prediction=float(booster.predict(xgb.DMatrix(np.asarray(fp,dtype=np.float32)))[0])
if not np.isfinite(prediction): raise RuntimeError('Nonfinite model output')
result={'model':'DRFP + upstream Buchwald-Hartwig XGBoost','repository':'https://github.com/reymond-group/drfp',
 'reaction_smiles':args.reaction,'yield_percent_raw':prediction,'fingerprint_bits':2048,
 'domain':'Buchwald-Hartwig HTE dataset; other reaction classes are outside the demonstrated training domain',
 'interpretation':'Prediction only. Input should include all reagents and catalysts. Values are not clipped or measured yields.'}
out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result),flush=True)
