"""Paired ranking and probability diagnostics. Unsupported ratios remain null."""
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss

def ratio(x,n):
    return float(x/n) if n else None

def alerts(score,days,ids,basis_points):
    order=np.lexsort((ids,-score,days))
    starts=np.r_[0,np.flatnonzero(np.diff(days[order]))+1,len(days)]
    mask=np.zeros(len(score),bool)
    for start,end in zip(starts,starts[1:]):
        mask[order[start:start+((end-start)*basis_points+9999)//10000]]=True
    return mask

def operating(y,mask):
    tp=int(y[mask].sum())
    fp=int(mask.sum())-tp
    fn=int(y.sum())-tp
    return dict(tp=tp,fp=fp,fn=fn,tn=len(y)-tp-fp-fn,
                precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn))

def report(y,raw,p,days,ids,threshold):
    if not all(np.isfinite(a).all() for a in (raw,p)) or not ((p>=0)&(p<=1)).all():
        raise ValueError("Invalid scores")
    bins=[]
    ix=np.minimum((p*10).astype(int),9)
    for i in range(10):
        hits=ix==i
        n=int(hits.sum())
        bins.append(dict(n=n,mean=ratio(p[hits].sum(),n),observed=ratio(y[hits].sum(),n)))
    return dict(rows=len(y),positives=int(y.sum()),ap=float(average_precision_score(y,raw)) if y.sum() else None,
        auc=float(roc_auc_score(y,raw)) if 0<y.sum()<len(y) else None,
        brier=float(brier_score_loss(y,p)),bins=bins,
        ece=sum(b['n']*abs(b['mean']-b['observed']) for b in bins if b['n'])/len(y),
        budgets={str(bp):operating(y,alerts(raw,days,ids,bp)) for bp in [10,50,100]},
        point=operating(y,p>=threshold))
