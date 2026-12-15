"""CPU inference through the original Parrot model, without Windows multiprocessing."""
import argparse
import json
import os
from pathlib import Path
import sys

os.environ.setdefault('WANDB_MODE','disabled')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
ROOT=Path(__file__).resolve().parents[1]
repo=ROOT/'repos/Parrot';sys.path.insert(0,str(repo))
os.chdir(repo)
import pandas as pd
import torch
import yaml
from models.parrot_model import ParrotConditionPredictionModel
from models.utils import inference_load, caonicalize_rxn_smiles

p=argparse.ArgumentParser();p.add_argument('--reaction',required=True);p.add_argument('--output',required=True)
a=p.parse_args();reaction=caonicalize_rxn_smiles(a.reaction)
if not reaction:raise ValueError('Invalid reaction SMILES')
cfg=yaml.safe_load((repo/'configs/config_inference_use_uspto.yaml').read_text())
ma=cfg['model_args'];ma.update({'use_temperature':False,'use_multiprocessing':False,
 'use_multiprocessing_for_evaluation':False,'process_count':1,'dataloader_num_workers':0,
 'thread_count':2,'silent':True,'wandb_project':None,'no_cache':True,'reprocess_input_data':True})
mapping=inference_load(**cfg['dataset_args'])
ma['decoder_args'].update({'tgt_vocab_size':len(mapping[0]),'condition_label_mapping':mapping})
torch.set_num_threads(2)
model=ParrotConditionPredictionModel('bert',ma['best_model_dir'],args=ma,use_cuda=False,cuda_device=-1)
df=pd.DataFrame({'text':[reaction],'labels':[[0]*7]})
conditions,temperatures=model.condition_beam_search(df,output_dir=ma['best_model_dir'],
 beam=cfg['inference_args']['beam'],test_batch_size=1,calculate_topk_accuracy=False)
rows=[]
for labels,score in conditions[0]:
 row=dict(zip(['catalyst1','solvent1','solvent2','reagent1','reagent2'],labels))
 row['score']=float(score);rows.append(row)
if not rows:raise RuntimeError('No predicted conditions')
result={'model':'Parrot USPTO Condition enhance','repository':'https://github.com/wangxr0526/Parrot',
 'reaction_smiles':reaction,'conditions':rows,'temperature_c':None,
 'note':'This USPTO checkpoint predicts condition categories, not temperature. Scores are not measured yields.'}
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('Parrot inference PASS',len(rows),'condition candidates',flush=True)
