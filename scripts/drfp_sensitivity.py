# -*- coding: utf-8 -*-
"""The same ligand and base sweep, asked of the DRFP + XGBoost regressor.

Running only rxn_yields would leave the second model's single number unexamined, and
the two models were asked with different bases to begin with: rxn_yields with P2Et and
DRFP with MTBD.  Sweeping both on one grid is what makes their answers comparable.

The components come from the Buchwald-Hartwig HTE table, so nothing here is outside
what the regressor was fitted on in those two columns.  The published bromo value is
reproduced before the sweep; if it does not match, the grid is not comparable to the
report and the run aborts.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import xgboost as xgb
from drfp import DrfpEncoder
from rdkit import Chem

BASELINE_BROMO = 77.24669647216797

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
    """Alphabetically sorted reactants, as the published DRFP inputs were written."""
    left = sorted([FIXED['amine'], ligand, base, FIXED['aryl_halide'],
                   FIXED['pd'], FIXED['additive']])
    return '%s>>%s' % ('.'.join(left), FIXED['product'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--output', required=True)
    args = ap.parse_args()

    booster = xgb.Booster(params={'nthread': 2})
    booster.load_model(args.model)

    def predict(rxn):
        for side in rxn.split('>'):
            for smi in side.split('.'):
                if smi and Chem.MolFromSmiles(smi) is None:
                    raise ValueError('invalid SMILES: ' + smi)
        fp = DrfpEncoder.encode([rxn], n_folded_length=2048, radius=3, rings=True)
        y = float(booster.predict(xgb.DMatrix(np.asarray(fp, dtype=np.float32)))[0])
        if not np.isfinite(y):
            raise RuntimeError('nonfinite model output')
        return y

    base_y = predict(build(LIGANDS['tBuXPhos'], BASES['MTBD']))
    if abs(base_y - BASELINE_BROMO) > 1e-4:
        raise RuntimeError('baseline did not reproduce: got %r, expected %r'
                           % (base_y, BASELINE_BROMO))

    rows = []
    for lname, lsmi in LIGANDS.items():
        for bname, bsmi in BASES.items():
            y = predict(build(lsmi, bsmi))
            rows.append({'ligand': lname, 'base': bname, 'yield_percent': y,
                         'is_report_baseline': lname == 'tBuXPhos' and bname == 'MTBD'})
            print('%-13s %-5s %7.2f %%' % (lname, bname, y), flush=True)

    lo = min(rows, key=lambda r: r['yield_percent'])
    hi = max(rows, key=lambda r: r['yield_percent'])
    result = {
        'model': 'DRFP + upstream Buchwald-Hartwig XGBoost',
        'repository': 'https://github.com/reymond-group/drfp',
        'what_varies': '리간드 4종과 염기 3종. rxn_yields 민감도와 같은 격자다.',
        'what_is_held_fixed': {k: FIXED[k] for k in ('aryl_halide', 'amine', 'pd', 'additive')},
        'substrate': '채택 경로 2단계의 브로모 중간체',
        'baseline_reproduced': base_y,
        'baseline_condition': 'tBuXPhos / MTBD. 보고서의 77.25 %가 이 칸이다.',
        'note_on_differing_baselines': (
            '두 모델의 보고서 값은 같은 조건이 아니다. rxn_yields는 P2Et, DRFP는 MTBD로 물었다. '
            '이 격자가 둘을 같은 조건에서 비교할 수 있게 한다.'),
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
            '예측일 뿐 실험 수율이 아니다. 기질과 아민은 여전히 학습 분포 밖이다. '
            '폭은 조건을 바꿨을 때 모델의 답이 얼마나 움직이는지를 보여줄 뿐이다.'),
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print('\n%d건, %.2f~%.2f %% (폭 %.2f %%p) -> %s'
          % (len(rows), lo['yield_percent'], hi['yield_percent'],
             result['summary']['spread_percentage_points'], out), flush=True)


if __name__ == '__main__':
    main()
