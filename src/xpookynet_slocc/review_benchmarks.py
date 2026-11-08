"""Bounded diagnostic experiments, explicitly distinct from production benchmarks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import tracemalloc
import numpy as np
from .duplicate_audit import pauli_fidelity, checked_vector
from .observables import pauli_specification
from .fast_observables import compute_fast_pauli_expectations


class CandidateReview:
    """Disk-backed fixed or half-cell shifted blocks; verified similarities only.

    Shifted blocks increase recall on some boundaries, not an exhaustive guarantee.
    The cap applies after deduplication of candidates across blocks.
    """
    def __init__(self, db, *, width=.25, shifted=False, cap=128, thresholds=(.999,), fingerprint_decimals=10):
        if width <= 0 or cap < 1 or any(not 0 <= t <= 1 for t in thresholds): raise ValueError('INVALID_SEARCH_POLICY')
        if type(fingerprint_decimals) is not int or not 0 <= fingerprint_decimals <= 15: raise ValueError('INVALID_FINGERPRINT_PRECISION')
        self.decimals=fingerprint_decimals
        self.db=db; self.width=width; self.shifted=shifted; self.cap=cap; self.thresholds=thresholds
        db.execute('CREATE TABLE vectors(id TEXT PRIMARY KEY,n INT,split TEXT,v BLOB,fp TEXT,b0 TEXT,b1 TEXT)')
        for key in ('fp','b0','b1'): db.execute(f'CREATE INDEX ix_{key} ON vectors(n,{key})')
        self.counts=Counter(); self.hits=Counter(); self.cross=Counter(); self.known=set(); self.known_detected=set()
        self.cross_candidates=0; self.cross_possible=0; self.seen=Counter()
    def add(self,row):
        n=row['n_qubits']; split=row['split']; a=checked_vector(row['pauli_expectations'],n,row['observable_ordering_version'])
        self.cross_possible += sum(v for (q,s),v in self.seen.items() if q==n and s!=split)
        self.seen[n,split]+=1
        rounded=np.round(a,self.decimals); rounded[rounded==0]=0
        fp=sha256(rounded.tobytes()).hexdigest()
        b0=json.dumps(np.floor(a[:3]/self.width).astype(int).tolist())
        b1=json.dumps(np.floor(a[:3]/self.width+.5).astype(int).tolist()) if self.shifted else None
        matches=self.db.execute('SELECT id,split,v FROM vectors WHERE n=? AND (fp=? OR b0=? OR b1=?) ORDER BY (fp=?) DESC,id LIMIT ?',
                                (n,fp,b0,b1,fp,self.cap+1)).fetchall()
        self.counts['truncated_records']+=len(matches)>self.cap
        for ident,other_split,blob in matches[:self.cap]:
            self.counts['candidate_pairs']+=1
            self.cross_candidates+=split!=other_split
            pair=frozenset((ident,row['sample_id']))
            f=pauli_fidelity(a,np.frombuffer(blob,dtype=np.float64),n,row['observable_ordering_version'])
            if pair in self.known and f>=min(self.thresholds): self.known_detected.add(pair)
            for threshold in self.thresholds:
                if f>=threshold:
                    self.hits[str(threshold)]+=1
                    self.cross[str(threshold)]+=split!=other_split
        self.db.execute('INSERT INTO vectors VALUES (?,?,?,?,?,?,?)',(row['sample_id'],n,split,a.tobytes(),fp,b0,b1))
        self.counts['records']+=1
    def report(self):
        return {**self.counts, 'thresholds':list(self.thresholds),
                'verified_pairs':{str(t):self.hits[str(t)] for t in self.thresholds},
                'cross_split_pairs':{str(t):self.cross[str(t)] for t in self.thresholds},
                'cross_split_candidates':self.cross_candidates,'all_same_system_cross_split_pairs':self.cross_possible,
                'known_fixture_pairs':len(self.known),'known_fixture_detected':len(self.known_detected),
                'known_fixture_recall':len(self.known_detected)/len(self.known) if self.known else None,
                'coverage':'Only bounded block/fingerprint candidates checked. Counts are lower bounds, not exhaustive frequencies.'}


def duplicate_fixture_benchmark(policy: dict) -> list[dict]:
    rng=np.random.default_rng(policy['fixture_seed']); rows=[]; truth=set()
    for i in range(policy['duplicate_fixture_pairs']):
        a=rng.normal(size=4)+1j*rng.normal(size=4); a/=np.linalg.norm(a)
        b=(np.exp(.7j)*a if i%2==0 else a+.004*(rng.normal(size=4)+1j*rng.normal(size=4)))
        b/=np.linalg.norm(b)
        assert abs(np.vdot(a,b))**2 >= .999
        truth.add(frozenset((f'{i:04}-a',f'{i:04}-b')))
        for suffix,state in (('a',a),('b',b)):
            rows.append({'sample_id':f'{i:04}-{suffix}','n_qubits':2,'split':'train' if suffix=='a' else 'test',
                         'pauli_expectations':compute_fast_pauli_expectations(state).expectations,
                         'observable_ordering_version':pauli_specification(2).ordering_version})
    results=[]
    for width in policy['candidate_widths']:
        for shifted in (False,True):
            for size in (32,policy['duplicate_fixture_pairs']):
                with tempfile.TemporaryDirectory() as tmp:
                    db=sqlite3.connect(Path(tmp)/'candidates.sqlite')
                    review=CandidateReview(db,width=width,shifted=shifted,cap=policy['candidate_cap'],fingerprint_decimals=policy.get('fingerprint_decimals',10))
                    review.known={frozenset((f'{i:04}-a',f'{i:04}-b')) for i in range(size)}
                    tracemalloc.start(); start=time.perf_counter()
                    for row in rows[:2*size]: review.add(row)
                    elapsed=time.perf_counter()-start; _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
                    db.commit(); result=review.report()
                    result.update(width=width,shifted=shifted,fingerprint_decimals=policy.get('fingerprint_decimals',10),seconds=elapsed,python_peak_bytes=peak,
                                  sqlite_bytes=(Path(tmp)/'candidates.sqlite').stat().st_size,
                                  nonmatching_candidate_fraction=1-result['verified_pairs']['0.999']/max(1,result['candidate_pairs']))
                    results.append(result); db.close()
    return results


def synthetic_catalog_benchmark(counts=(100,1000,5000), repetitions=3) -> list[dict]:
    """JSON parsing and SQLite index build only. No shard recovery claim."""
    results=[]
    for count in counts:
        payload=json.dumps({'commits':[{'path':f'shard-{i:012}.commit.json','sha256':sha256(str(i).encode()).hexdigest(),
                     'rows':1000,'first_work_unit':i*1000} for i in range(count)]}).encode()
        timings=[]
        with tempfile.TemporaryDirectory() as tmp:
            for repetition in range(repetitions):
                db=sqlite3.connect(Path(tmp)/f'{repetition}.sqlite')
                start=time.perf_counter(); parsed=json.loads(payload); parse=time.perf_counter()-start
                db.execute('CREATE TABLE catalog(path TEXT PRIMARY KEY,digest TEXT,rows INT)')
                start=time.perf_counter()
                db.executemany('INSERT INTO catalog VALUES (?,?,?)',[(r['path'],r['sha256'],r['rows']) for r in parsed['commits']]); db.commit()
                rebuild=time.perf_counter()-start
                start=time.perf_counter()
                for i in range(100): db.execute('SELECT digest FROM catalog WHERE path=?',(f'shard-{i%count:012}.commit.json',)).fetchone()
                lookup=time.perf_counter()-start
                db.close(); timings.append({'parse_seconds':parse,'index_build_seconds':rebuild,'100_index_lookups_seconds':lookup})
            results.append({'kind':'synthetic_catalog_only','commit_count':count,'real_payload_rows':0,
                            'manifest_bytes':len(payload),'sqlite_bytes':(Path(tmp)/'0.sqlite').stat().st_size,'repetitions':timings})
    return results
