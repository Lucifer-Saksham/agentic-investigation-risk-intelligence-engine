"""Redirect the v1 forward scorer to freshly generated, selected fits only."""
import json
from pathlib import Path
from threadpoolctl import threadpool_limits
from experiments import predictive

fresh = {}
for selection in Path('artifacts/fits').glob('*/selected.json'):
    spec = json.loads(selection.read_text())
    family = spec['method']
    if family in fresh or spec != dict(method=family, leaves=31, child=200):
        raise ValueError('Ambiguous or changed selection, inspect development results')
    fresh[family] = selection.parent
predictive.FITS = [(fresh['graph' if name.startswith('graph') else 'tabular'], name)
                   for _, name in predictive.FITS]
with threadpool_limits(limits=1, user_api='blas'):
    predictive.forward()
