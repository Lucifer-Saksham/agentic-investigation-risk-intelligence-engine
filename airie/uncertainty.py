"""Paired, descriptive uncertainty for fixed rankings and investigation tasks."""
import numpy as np

def interval(draws):
    valid=np.asarray([v for v in draws if np.isfinite(v)])
    return dict(valid=len(valid),invalid=len(draws)-len(valid),
        bounds=np.percentile(valid,[2.5,97.5]).tolist() if valid.size else None)

def clustered(difference,groups,n=2000,seed=17):
    """Resample template clusters jointly. Weight cases equally inside each draw."""
    unique,labels=np.unique(groups,return_inverse=True)
    if not len(unique) or len(difference)!=len(groups):
        raise ValueError('No paired units')
    totals=np.bincount(labels,weights=difference)
    counts=np.bincount(labels)
    sample=np.random.default_rng(seed).integers(len(unique),size=(n,len(unique)))
    return dict(estimate=float(np.mean(difference)),clusters=len(unique),weak=len(unique)<10,
        **interval(totals[sample].sum(axis=1)/counts[sample].sum(axis=1)))

def minute_weights(length,rng,block=1440):
    if length<1 or block<1:
        raise ValueError('Invalid horizon')
    events=np.zeros(length+1,np.int32)
    for remaining in range(length,0,-block):
        start=rng.integers(length)
        stop=start+min(remaining,block)
        events[start]+=1
        events[min(stop,length)]-=1
        if stop>length:
            events[0]+=1
            events[stop-length]-=1
    return events[:-1].cumsum()

class Ranking:
    """Compute weighted AP only at thresholds containing positive examples."""
    def __init__(self,y,scores,minutes):
        positives=np.asarray(y,dtype=bool)
        self.pos_minute=minutes[positives]
        self.thresholds=np.unique(scores[positives])[::-1]
        self.groups=np.searchsorted(-self.thresholds,-scores)
        self.pos_groups=self.groups[positives]
        self.minutes=minutes

    def ap(self,weights):
        size=len(self.thresholds)
        hits=np.bincount(self.pos_groups,weights=weights[self.pos_minute],minlength=size)
        if hits.sum()==0:
            return np.nan
        counts=np.bincount(self.groups,weights=weights[self.minutes],minlength=size+1)[:size].cumsum()
        return float(hits@(hits.cumsum()/np.maximum(counts,1))/hits.sum())

def moving(y,minutes,ref,alt,alert_ref,alert_alt,n=2000,seed=17):
    minutes=np.asarray(minutes,dtype=np.int64)
    minutes=minutes-minutes.min()
    length=int(minutes.max()+1)
    rng=np.random.default_rng(seed)
    left,right=Ranking(y,ref,minutes),Ranking(y,alt,minutes)
    net=np.bincount(minutes,weights=y*(alert_alt.astype(int)-alert_ref.astype(int)),minlength=length)
    pos=np.bincount(minutes,weights=y,minlength=length)
    ap,recall=[],[]
    for _ in range(n):
        weight=minute_weights(length,rng)
        denom=weight@pos
        ap.append(right.ap(weight)-left.ap(weight))
        recall.append(float(weight@net/denom) if denom else np.nan)
    units=np.bincount(minutes//1440)
    support=int(np.searchsorted(np.sort(units)[::-1].cumsum(),.99*len(y))+1)
    return dict(ap=interval(ap),recall=interval(recall),units=len(units),support99=support,weak=support<10)
