"""Inference with upstream Suzuki-Miyaura weights and training-split normalization."""
import argparse
import json
import os
from pathlib import Path
os.environ.setdefault('WANDB_MODE','disabled')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
import numpy as np
import pandas as pd
import torch
from transformers import BertForSequenceClassification
from rxnfp.tokenization import SmilesTokenizer

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--reaction')
parser.add_argument('--output',required=True)
args=parser.parse_args()
repo=ROOT/'repos/rxn_yields'
checkpoint=repo/'trained_models/suzuki_miyaura/random_split_0_split_4032/checkpoint-3780-epoch-15'
data=pd.read_csv(repo/'data/Suzuki-Miyaura/random_splits/random_split_0.tsv',sep='\t')
reaction=args.reaction or str(data.iloc[4032]['rxn'])
train=data.iloc[:4032]['y']
if not train.between(0,1).all():raise RuntimeError('Unexpected label units in the pinned Suzuki-Miyaura dataset')
mean=float(train.mean());std=float(train.std(ddof=1))
tokenizer=SmilesTokenizer(str(checkpoint/'vocab.txt'),do_lower_case=False)
tokens=tokenizer.tokenize(reaction)
if len(tokens)>298: raise ValueError('Reaction exceeds this checkpoint\'s 300-token limit; refusing silent truncation')
inputs=tokenizer([reaction],padding='max_length',max_length=300,truncation=False,return_tensors='pt')
torch.set_num_threads(2)
model,info=BertForSequenceClassification.from_pretrained(str(checkpoint),local_files_only=True,output_loading_info=True)
if info['missing_keys'] or info['unexpected_keys'] or info.get('mismatched_keys'):
 raise RuntimeError('Checkpoint did not load exactly: '+repr(info))
model.eval()
with torch.no_grad(): z=float(model(**inputs).logits[0,0])
prediction=z*std+mean
if not np.isfinite(prediction): raise RuntimeError('Nonfinite prediction')
result={'model':'rxn_yields Suzuki-Miyaura random_split_0 epoch15','repository':'https://github.com/rxn4chemistry/rxn_yields',
 'reaction_smiles':reaction,'yield_percent_raw':100.0*prediction,'yield_fraction_raw':prediction,'standardized_prediction':z,
 'normalization':{'mean':mean,'sample_std':std,'training_rows':4032,'training_label_unit':'fraction (0-1)'},
 'domain':'Suzuki-Miyaura HTE dataset; other reaction classes are outside the demonstrated training domain',
 'interpretation':'Prediction only, not an experimental yield. Unclipped output; include catalysts/reagents in input.'}
out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result),flush=True)
