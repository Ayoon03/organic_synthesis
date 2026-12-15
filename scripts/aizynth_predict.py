import argparse
import json
from pathlib import Path
from aizynthfinder.aizynthfinder import AiZynthFinder

p=argparse.ArgumentParser()
p.add_argument('--smiles',required=True)
p.add_argument('--config',required=True)
p.add_argument('--output',required=True)
p.add_argument('--seconds',type=int,default=60)
p.add_argument('--iterations',type=int,default=30)
a=p.parse_args()
finder=AiZynthFinder(configfile=a.config)
finder.expansion_policy.select('uspto')
finder.filter_policy.select('uspto')
finder.stock.select('zinc')
finder.target_smiles=a.smiles
finder.config.search.time_limit=a.seconds
finder.config.search.iteration_limit=a.iterations
finder.prepare_tree();finder.tree_search(show_progress=False);finder.build_routes()
result={'model':'AiZynthFinder','repository':'https://github.com/MolecularAI/aizynthfinder',
 'target_smiles':a.smiles,'statistics':finder.extract_statistics(),'routes':finder.routes.dicts}
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2,default=str),encoding='utf-8')
print('AiZynthFinder routes:',len(finder.routes),flush=True)
