"""Disk-backed bounded candidate search; no claim of exhaustive deduplication."""
from hashlib import sha256
import json
import sqlite3
import numpy as np
from .observables import pauli_specification, squared_sum_tolerance, RANGE_TOLERANCE


def checked_vector(values, n: int, ordering_version: str) -> np.ndarray:
    spec=pauli_specification(n)
    a=np.asarray(values,dtype=np.float64)
    if ordering_version!=spec.ordering_version or a.shape!=(len(spec.labels),): raise ValueError('INVALID_PAULI_ORDER_OR_DIMENSION')
    if not np.isfinite(a).all() or np.max(np.abs(a))>1+RANGE_TOLERANCE: raise ValueError('INVALID_PAULI_VALUES')
    if abs(float(a@a)-(2**n-1))>squared_sum_tolerance(n): raise ValueError('INVALID_PAULI_PURITY_SUM')
    return a


def pauli_fidelity(left, right, n: int, ordering_version: str) -> float:
    """Squared overlap for already physically validated pure-state references.

    Scalar checks alone do not establish physicality of arbitrary Pauli vectors.
    Small roundoff excursions are returned unchanged; significant ones rejected.
    """
    a=checked_vector(left,n,ordering_version); b=checked_vector(right,n,ordering_version)
    value=float((1+a@b)/(2**n))
    tolerance=2*squared_sum_tolerance(n)/(2**n)
    if value < -tolerance or value > 1+tolerance: raise ValueError('FIDELITY_OUT_OF_RANGE')
    return value


class DuplicateIndex:
    def __init__(self, db: sqlite3.Connection, policy: dict):
        self.db=db; self.policy=policy
        db.execute('CREATE TABLE dup (id TEXT PRIMARY KEY,n INTEGER,split TEXT,engine TEXT,lineage TEXT,fingerprint TEXT,block TEXT,vector BLOB)')
        db.execute('CREATE INDEX dup_fp ON dup(n,fingerprint)'); db.execute('CREATE INDEX dup_block ON dup(n,block)')
        db.execute('CREATE INDEX dup_lineage ON dup(lineage)')
        self.counts={k:0 for k in ('records','candidate_pairs','numerically_identical_pairs','confirmed_near_pairs','cross_split_identical','cross_split_near','cross_engine_pairs','lineage_cross_split','candidate_truncations','duplicate_ids')}
        self.examples=[]
    def add(self,row: dict) -> None:
        n=row['n_qubits']; a=checked_vector(row['pauli_expectations'],n,row['observable_ordering_version']); p=self.policy
        rounded=np.round(a,p['fingerprint_decimals']); rounded[rounded==0]=0
        fp=sha256(rounded.tobytes()).hexdigest()
        block=json.dumps(np.floor(a[[0,1,2]]/p['block_width']).astype(int).tolist())
        lineage=row.get('state_group_id')
        if lineage and self.db.execute('SELECT 1 FROM dup WHERE lineage=? AND split!=? LIMIT 1',(lineage,row['split'])).fetchone(): self.counts['lineage_cross_split']+=1
        limit=p['max_candidates_per_record']
        candidates=self.db.execute('SELECT id,split,engine,vector FROM dup WHERE n=? AND (fingerprint=? OR block=?) ORDER BY (fingerprint=?) DESC,id LIMIT ?', (n,fp,block,fp,limit+1)).fetchall()
        if len(candidates)>limit: self.counts['candidate_truncations']+=1
        for ident,split,engine,blob in candidates[:limit]:
            self.counts['candidate_pairs']+=1
            f=pauli_fidelity(a,np.frombuffer(blob,dtype=np.float64),n,row['observable_ordering_version'])
            identical=f>=1-p['identity_infidelity_tolerance']; near=f>=p['near_duplicate_fidelity']
            if identical: self.counts['numerically_identical_pairs']+=1
            elif near: self.counts['confirmed_near_pairs']+=1
            if near:
                self.counts['cross_engine_pairs']+=int(engine!=row['generator_engine'])
                if split!=row['split']: self.counts['cross_split_identical' if identical else 'cross_split_near']+=1
                if len(self.examples)<p['max_reported_pairs']:
                    self.examples.append({'ids':[ident,row['sample_id']],'fidelity':f,'numerically_identical':identical,'cross_split':split!=row['split'],'cross_engine':engine!=row['generator_engine']})
        try:self.db.execute('INSERT INTO dup VALUES (?,?,?,?,?,?,?,?)',(row['sample_id'],n,row['split'],row['generator_engine'],lineage,fp,block,a.tobytes()))
        except sqlite3.IntegrityError:self.counts['duplicate_ids']+=1
        self.counts['records']+=1
    def report(self) -> dict:
        return {**self.counts,'examples':self.examples,'policy':self.policy,
            'coverage':'Approximate: full-vector rounded fingerprint OR first-three-component fixed-width block, capped prior candidates per record. Boundary and cap misses are possible. Numerical identity is not symbolic proof; no global duplicate-freedom claim.'}


def held_out_family_analysis(family_classes: dict, held_out: list[str]) -> dict:
    """Evaluation proposal only; never modifies committed split assignments."""
    training={c for f,counts in family_classes.items() if f not in held_out for c,count in counts.items() if count}
    testing={c for f,counts in family_classes.items() if f in held_out for c,count in counts.items() if count}
    unknown=set(held_out)-set(family_classes)
    if unknown: raise ValueError('Unknown held-out family')
    return {'held_out_families':held_out,'training_classes':sorted(training),'held_out_classes':sorted(testing),
            'held_out_classes_missing_from_training':sorted(testing-training),
            'assignment_policy':'proposal slocc_family_holdout_v1: entire named families test-only; must be a new release split policy, not retrofit'}
