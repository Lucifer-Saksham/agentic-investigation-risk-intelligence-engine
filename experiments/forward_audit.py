"""Cross-check the isolated v1 forward pass against the preserved arrays and alternative metrics."""
import json
from pathlib import Path

import duckdb
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from airie.data import SPLIT
from airie.metrics import operating, report

ROOT = Path('artifacts/stage3-v1/artifacts')
OLD = Path('artifacts/forward-v1')


def queue(raw, ids, days):
    flagged = np.zeros(len(raw), bool)
    for day in np.unique(days):
        rows = np.flatnonzero(days == day)
        order = np.argsort(ids[rows])
        rows = rows[order]
        flagged[rows[np.argsort(-raw[rows], kind='stable')[:int(np.ceil(len(rows)/200))]]] = True
    return flagged


def verify(y, raw, p, ids, days, threshold, ref):
    order = np.argsort(-raw)
    endpoints = np.r_[np.flatnonzero(np.diff(raw[order])), len(y)-1]
    hits = y[order].cumsum()[endpoints]
    precision = hits/(endpoints+1)
    recall = hits/y.sum()
    np.testing.assert_allclose(precision @ np.diff(np.r_[0, recall]), ref['ap'])
    np.testing.assert_allclose(np.mean((p-y)**2), ref['brier'], rtol=1e-5)
    bins = np.searchsorted(np.arange(1,10)/10, p, side='right')
    for i, b in enumerate(ref['bins']):
        m = bins == i
        assert m.sum() == b['n']
        if m.any():
            np.testing.assert_allclose([p[m].mean(),y[m].mean()], [b['mean'],b['observed']])
    for mask, stats in [(queue(raw,ids,days),ref['budgets']['50']),(p>=threshold,ref['point'])]:
        assert list(confusion_matrix(y,mask).ravel()) == [stats[k] for k in ('tn','fp','fn','tp')]
        for value,k in zip(precision_recall_fscore_support(y,mask,average='binary',zero_division=0),
                           ('precision','recall','f1')):
            np.testing.assert_allclose(value, stats[k] or 0)


def main():
    db = duckdb.connect('data/ledger.duckdb', read_only=True)
    db.execute("set threads=2")
    db.execute("set memory_limit='1500MB'")
    db.execute("""create temp table known as select unnest([src,dst]) account from edges
                  where ts<=?::timestamp""",[SPLIT['blocks']['train']['end']])
    rows = db.execute("""select id,ts,label,src=dst looped, pair_count>0 repeat_pair,
        (src in (select account from known) and dst in (select account from known)) familiar
        from edges join 'data/labels.parquet' using(id) join 'data/graph.parquet' using(id)
        where ts>=?::timestamp order by ts,id""",[SPLIT['blocks']['sealed']['start']]).fetchnumpy()
    db.close()
    y,ids = rows['label'],rows['id']
    days = rows['ts'].astype('datetime64[D]')
    late = days >= np.datetime64('2022-09-11')
    masks = dict(all=ids>0,both_known=rows['familiar'],any_unseen=~rows['familiar'],
                 sparse_tail=late,through_sep10=~late,self_loop=rows['looped'],repeat_pair=rows['repeat_pair'])
    results = {}
    fresh = ROOT/'forward-v1'
    assert len(list(fresh.glob('*.npz'))) == 11
    for path in sorted(fresh.glob('*.npz')):
        with np.load(path) as scores, np.load(OLD/path.name) as previous:
            np.testing.assert_array_equal(scores['ids'],ids)
            for field in ('ids','p','raw'):
                np.testing.assert_array_equal(scores[field],previous[field])
            raw,p = scores['raw'],scores['p']
        info = json.loads(path.with_suffix('.json').read_text())
        old = json.loads((OLD/path.name).with_suffix('.json').read_text())
        for k in ('cohorts','pr','sensitivity','threshold'):
            assert info[k]==old[k],(path,k)
        if '-17-' not in path.name:
            continue
        global_alerts = queue(raw,ids,days)
        results[path.stem] = {}
        for name,m in masks.items():
            stats = info['cohorts'].get(name) or report(y[m],raw[m],p[m],days[m],ids[m],info['threshold'])
            if stats['positives']:
                verify(y[m],raw[m],p[m],ids[m],days[m],info['threshold'],stats)
            stats.update(global_budget=operating(y[m],global_alerts[m]),negative=int(m.sum()-y[m].sum()),
                         prevalence=float(y[m].mean()))
            results[path.stem][name] = stats
    assert (fresh/'paired.json').read_bytes()==(OLD/'paired.json').read_bytes()
    (ROOT/'independent.json').write_text(json.dumps(results,indent=2))
    print('11 score arrays and paired intervals match. Primary metrics checked.')


if __name__ == '__main__':
    main()
