"""Streaming moments/histograms and exact disk-backed quantiles for audits."""
import math
import sqlite3
import numpy as np
from .observables import pauli_specification


class CoverageMetrics:
    def __init__(self, db: sqlite3.Connection):
        self.db=db; self.stats={}
        db.execute('CREATE TABLE metrics (g TEXT,k TEXT,v REAL)')
        db.execute('CREATE INDEX metrics_sorted ON metrics(g,k,v)')
    def add(self,group: str,key: str,value: float,edges=None) -> None:
        value=float(value)
        if not math.isfinite(value): raise ValueError('Nonfinite coverage metric')
        edges=np.asarray(np.linspace(0,1,21) if edges is None else edges,dtype=float)
        if len(edges)<2 or not np.all(np.diff(edges)>0): raise ValueError('Invalid histogram edges')
        identity=(group,key)
        if identity not in self.stats:self.stats[identity]={'count':0,'mean':0.,'m2':0.,'min':value,'max':value,'edges':edges.tolist(),'hist':[0]*(len(edges)-1),'underflow':0,'overflow':0}
        s=self.stats[identity]
        if s['edges']!=edges.tolist(): raise ValueError('Histogram policy changed')
        s['count']+=1; delta=value-s['mean']; s['mean']+=delta/s['count']; s['m2']+=delta*(value-s['mean']); s['min']=min(s['min'],value); s['max']=max(s['max'],value)
        if value<edges[0]:s['underflow']+=1
        elif value>edges[-1]:s['overflow']+=1
        else:s['hist'][min(len(edges)-2,int(np.searchsorted(edges,value,side='right')-1))]+=1
        self.db.execute('INSERT INTO metrics VALUES (?,?,?)',(group,key,value))
    def report(self) -> dict:
        self.db.commit(); result={}
        for (group,key),s in sorted(self.stats.items()):
            quantiles=[]
            for q in (.05,.5,.95):
                pos=q*(s['count']-1); lo=int(pos); frac=pos-lo
                values=[r[0] for r in self.db.execute('SELECT v FROM metrics WHERE g=? AND k=? ORDER BY v LIMIT 2 OFFSET ?',(group,key,lo))]
                quantiles.append(values[0]*(1-frac)+values[-1]*frac)
            result.setdefault(group,{})[key]={'count':s['count'],'mean':s['mean'],'std':math.sqrt(max(0,s['m2']/s['count'])),'minimum':s['min'],'maximum':s['max'],'quantiles_05_50_95':quantiles,'histogram_edges':s['edges'],'histogram_counts':s['hist'],'underflow':s['underflow'],'overflow':s['overflow']}
        return result


def state_metrics(row: dict) -> dict[str,float]:
    """Pure-state entropies and CKW-derived pair concurrence; no reconstruction.

    For pure 3Q: C_ij²=(t_i+t_j-t_k-tau)/2, t_i=4*s0²*s1².
    Negative roundoff within 1e-10 is explicitly diagnosed before sqrt(0).
    This is a diversity diagnostic, not a replacement classification check.
    """
    n=row['n_qubits']; result={}
    sv=row['schmidt_singular_values']; tangles=[]
    for q,values in enumerate(sv):
        a=np.asarray(values); probabilities=a*a
        result[f'schmidt_min_q{q}']=float(a.min())
        result[f'entropy_q{q}']=float(-sum(p*np.log2(p) for p in probabilities if p>0))
        tangles.append(float(4*np.prod(probabilities)))
    if row['concurrence'] is not None:result['concurrence']=row['concurrence']
    if row['three_tangle'] is not None:result['three_tangle']=row['three_tangle']
    if n==3:
        for i,j,k in ((0,1,2),(0,2,1),(1,2,0)):
            squared=(tangles[i]+tangles[j]-tangles[k]-(row['three_tangle'] or 0))/2
            if squared < -1e-10: raise ValueError('INCONSISTENT_CKW_DIVERSITY')
            result[f'pair_concurrence_q{i}q{j}']=float(np.sqrt(max(0,squared)))
            result[f'ckw_negative_roundoff_q{i}q{j}']=min(0,squared)
    labels=pauli_specification(n).labels; mapping=dict(zip(labels,row['pauli_expectations']))
    for q in range(n):
        for axis in 'XYZ':
            label=['I']*n; label[n-1-q]=axis
            result[f'bloch_{axis}_q{q}']=mapping[''.join(label)]
    return result
