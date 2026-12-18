# -*- coding: utf-8 -*-
"""Ligand and base sensitivity for the adopted step 2, inside the training vocabulary.

The three yield numbers in the report vary along one axis only: the halide.  Every
one of them was asked with the same conditions, the HTE combination with the highest
mean yield, so the report could not say what happens when the ligand or the base
changes.  This sweeps the 4 ligands and 3 bases that the Buchwald-Hartwig HTE table
actually contains, holding the aryl halide, the amine, the palladium precatalyst and
the additive fixed.  Nothing outside that table is introduced: a component the
tokenizer does not know would put the input outside the distribution, and the run
records unk_tokens per reaction so that can be checked rather than assumed.

The normalisation constants are the ones recorded with the published predictions, and
the script reproduces the published bromo value before it sweeps.  If that check ever
fails the sweep is not comparable to the report's numbers and the run aborts.
"""
import argparse
import json
import os
from pathlib import Path

os.environ.setdefault('WANDB_MODE', 'disabled')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

import torch
from transformers import BertForSequenceClassification
from rxnfp.tokenization import SmilesTokenizer

MEAN = 32.70961316731369
STD = 27.162499161167496
BASELINE_BROMO = 70.10168186343357

# Dreher_and_Doyle_input_data.xlsx, canonicalised with Chem.MolToSmiles.
LIGANDS = {
    'tBuXPhos': 'CC(C)c1cc(C(C)C)c(-c2ccccc2P(C(C)(C)C)C(C)(C)C)c(C(C)C)c1',
    'XPhos': 'CC(C)c1cc(C(C)C)c(-c2ccccc2P(C2CCCCC2)C2CCCCC2)c(C(C)C)c1',
    'tBuBrettPhos': 'COc1ccc(OC)c(P(C(C)(C)C)C(C)(C)C)c1-c1c(C(C)C)cc(C(C)C)cc1C(C)C',
    'AdBrettPhos': 'COc1ccc(OC)c(P([C@]23C[C@H]4C[C@H](C[C@H](C4)C2)C3)[C@]23C[C@H]4C[C@H](C[C@H](C4)C2)C3)c1-c1c(C(C)C)cc(C(C)C)cc1C(C)C',
}
BASES = {
    'P2Et': 'CCN=P(N=P(N(C)C)(N(C)C)N(C)C)(N(C)C)N(C)C',
    'BTMG': 'CN(C)C(=NC(C)(C)C)N(C)C',
    'MTBD': 'CN1CCCN2CCCN=C12',
}

FIXED = {
    'aryl_halide': 'Cc1ccc(Sc2ccccc2Br)c(C)c1',
    'amine': 'C1CNCCN1',
    'pd': 'O=S(=O)(O[Pd]1c2ccccc2-c2ccccc2N~1)C(F)(F)F',
    'additive': 'c1ccc(-c2ccon2)cc1',
    'product': 'Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1',
}


def build(ligand, base):
    """aryl_halide.amine.pd_catalyst.ligand.base.additive>>product"""
    return '%s.%s.%s.%s.%s.%s>>%s' % (
        FIXED['aryl_halide'], FIXED['amine'], FIXED['pd'],
        ligand, base, FIXED['additive'], FIXED['product'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--checkpoint', required=True)
    ap.add_argument('--output', required=True)
    args = ap.parse_args()

    ckpt = Path(args.checkpoint)
    tok = SmilesTokenizer(str(ckpt / 'vocab.txt'), do_lower_case=False)
    torch.set_num_threads(2)
    model, info = BertForSequenceClassification.from_pretrained(
        str(ckpt), local_files_only=True, output_loading_info=True)
    if info['missing_keys'] or info['unexpected_keys'] or info.get('mismatched_keys'):
        raise RuntimeError('checkpoint did not load exactly: ' + repr(info))
    model.eval()

    def predict(rxn):
        toks = tok.tokenize(rxn)
        if len(toks) > 298:
            raise ValueError('input exceeds the 300-token limit; refusing silent truncation')
        unk = sum(1 for t in toks if t == '[UNK]')
        inputs = tok([rxn], padding='max_length', max_length=300,
                     truncation=False, return_tensors='pt')
        with torch.no_grad():
            z = float(model(**inputs).logits[0, 0])
        return z * STD + MEAN, len(toks), unk

    base_y, _, _ = predict(build(LIGANDS['tBuXPhos'], BASES['P2Et']))
    if abs(base_y - BASELINE_BROMO) > 1e-6:
        raise RuntimeError('baseline did not reproduce: got %r, expected %r'
                           % (base_y, BASELINE_BROMO))

    rows = []
    for lname, lsmi in LIGANDS.items():
        for bname, bsmi in BASES.items():
            rxn = build(lsmi, bsmi)
            y, n, unk = predict(rxn)
            rows.append({'ligand': lname, 'base': bname, 'yield_percent': y,
                         'n_tokens': n, 'unk_tokens': unk,
                         'is_report_baseline': lname == 'tBuXPhos' and bname == 'P2Et'})
            print('%-13s %-5s %7.2f %%  unk=%d' % (lname, bname, y, unk), flush=True)

    ys = [r['yield_percent'] for r in rows]
    lo = min(rows, key=lambda r: r['yield_percent'])
    hi = max(rows, key=lambda r: r['yield_percent'])
    result = {
        'model': 'rxn_yields Buchwald-Hartwig FullCV_01_split_2768 checkpoint-1730-epoch-10',
        'repository': 'https://github.com/rxn4chemistry/rxn_yields',
        'what_varies': '리간드 4종과 염기 3종. 둘 다 Dreher & Doyle HTE 표에 실제로 들어 있는 것뿐이다.',
        'what_is_held_fixed': {k: FIXED[k] for k in ('aryl_halide', 'amine', 'pd', 'additive')},
        'substrate': '채택 경로 2단계의 브로모 중간체',
        'vocabulary_check': '모든 반응의 unk_tokens가 0이어야 어휘 안이다. 아래 표에 함께 적었다.',
        'baseline_reproduced': base_y,
        'normalization': {'mean': MEAN, 'sample_std': STD,
                          'derivation': 'FullCV_01 Output percent, iloc[:2767]; '
                                        '공개된 예측값과 같은 상수'},
        'convention': {'order': 'aryl_halide.amine.pd_catalyst.ligand.base.additive>>product',
                       'source': 'rxn_yields/data.py generate_buchwald_hartwig_rxns'},
        'grid': rows,
        'summary': {
            'n': len(rows),
            'min_percent': lo['yield_percent'],
            'min_at': '%s / %s' % (lo['ligand'], lo['base']),
            'max_percent': hi['yield_percent'],
            'max_at': '%s / %s' % (hi['ligand'], hi['base']),
            'spread_percentage_points': hi['yield_percent'] - lo['yield_percent'],
            'report_baseline_percent': BASELINE_BROMO,
        },
        'interpretation': (
            '예측일 뿐 실험 수율이 아니다. 어휘 안에서 리간드와 염기만 바꾼 결과이며, '
            '기질과 아민은 여전히 이 회귀기의 학습 분포 밖이다. 폭은 조건을 바꿨을 때 '
            '모델의 답이 얼마나 움직이는지를 보여줄 뿐 어느 조건이 옳은지를 말하지 않는다.'),
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print('\n%d건, %.2f~%.2f %% (폭 %.2f %%p) -> %s'
          % (len(rows), lo['yield_percent'], hi['yield_percent'],
             result['summary']['spread_percentage_points'], out), flush=True)


if __name__ == '__main__':
    main()
