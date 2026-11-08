"""Read-only candidate review; writes only new review artifacts, never generates production."""
import json
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import resource
import sqlite3
import tempfile
import time
from xpookynet_slocc.release_readiness import inventory, iter_records, review_pair, evaluation_assignment, production_budget, decision
from xpookynet_slocc.review_benchmarks import CandidateReview, duplicate_fixture_benchmark, synthetic_catalog_benchmark
from xpookynet_slocc.scientific_audit import audit_dataset

ROOT=Path(__file__).resolve().parents[1]

def main():
    start=time.perf_counter()
    policy=json.loads((ROOT/'configs/slocc_review_policy_v1.json').read_text())
    root=ROOT/'datasets/slocc/release_candidate_v2/A/pilot'
    old_path=root.parent/'scientific_audit.json'; old=json.loads(old_path.read_text())
    before=inventory(root)
    original_hash=sha256(old_path.read_bytes()).hexdigest()
    print('Verifying original candidate scientific records, manifest and checksums',flush=True)
    audit_start=time.perf_counter()
    fresh=audit_dataset(root,json.loads((ROOT/'configs/slocc_release_candidate.json').read_text()))
    audit_seconds=time.perf_counter()-audit_start
    assert fresh==old, 'ORIGINAL_AUDIT_CHANGED'
    pairs=[p for p in old['duplicates']['examples'] if p['cross_split']]
    ids={i for p in pairs for i in p['ids']}; selected={}
    protocols={
        'held_out_states':{'version':'slocc_evaluation_v1','mode':'held_out_states'},
        'vacuum_w_holdout':{'version':'slocc_evaluation_v1','mode':'held_out_family','held_out_families':['vacuum_w']},
        'single_w_holdout':{'version':'slocc_evaluation_v1','mode':'held_out_family','held_out_families':['single_excitation_w']},
        'generalized_ghz_holdout':{'version':'slocc_evaluation_v1','mode':'held_out_family','held_out_families':['generalized_ghz']},
        'exploratory_to_targeted':{'version':'slocc_evaluation_v1','mode':'domain_transfer','training_engine':'exploratory'},
        'targeted_to_exploratory':{'version':'slocc_evaluation_v1','mode':'domain_transfer','training_engine':'targeted'}}
    summaries={k:defaultdict(Counter) for k in protocols}; digests={k:sha256() for k in protocols}
    feature_names=['generator_engine','logical_circuit_depth','controlled_gate_count','topology_group','preparation_family',
                   'initial_pauli_labels','basis_adaptation','certificate_type','angle_distribution_id']
    train=defaultdict(lambda:defaultdict(Counter)); test=defaultdict(Counter); class_train=Counter(); class_test=Counter()
    with tempfile.TemporaryDirectory() as tmp:
        db=sqlite3.connect(Path(tmp)/'search.sqlite')
        search=CandidateReview(db,cap=policy['candidate_cap'],thresholds=policy['fidelity_thresholds'])
        for row in iter_records(root):
            search.add(row)
            if row['sample_id'] in ids: selected[row['sample_id']]=row
            label=row['verified_slocc_class']; n=row['n_qubits']
            for key,protocol in protocols.items():
                role=evaluation_assignment(row,protocol); summaries[key][role][label]+=1
                digests[key].update(json.dumps([row['sample_id'],role],separators=(',',':')).encode())
            fit=row['split']=='train'
            (class_train if fit else class_test)[n,label]+=1
            sampling=json.loads(row['sampling_json'])
            values={key:row.get(key) for key in feature_names}
            values['basis_adaptation']=len(row['basis_adaptation'] or [])
            values['logical_circuit_depth']=row['logical_circuit_depth']//policy['depth_bin_width']
            values['sampling_policy']=sampling.get('amplitude_distribution',sampling.get('angle_distribution_id'))
            for key,value in values.items():
                category=json.dumps(value,sort_keys=True)
                if fit: train[key][n,category][label]+=1
                else:test[key][n,category,label]+=1
        candidates=search.report(); db.close()
    bias={}
    for key,counts in test.items():
        correct=unknown=total=0
        for (n,category,label),count in counts.items():
            learned=train[key].get((n,category),{})
            fallback={c:v for (q,c),v in class_train.items() if q==n}
            prediction=min(learned or fallback,key=lambda c:(-(learned or fallback)[c],c))
            correct+=count*(prediction==label); unknown+=count*(not learned); total+=count
        bias[key]={'test_count':total,'accuracy':correct/total,'unknown_category_fraction':unknown/total}
    prior=json.loads((ROOT/'docs/slocc_phase8_audit.json').read_text())
    report={'version':'slocc_review_v1','policy':policy,'policy_sha256':sha256((ROOT/'configs/slocc_review_policy_v1.json').read_bytes()).hexdigest(),
            'candidate':str(root.relative_to(ROOT)), 'original_audit_sha256':original_hash,'audit_unchanged':fresh==old,
            'reverification_seconds':audit_seconds,'counts':{'accepted':old['accepted'],'rejected':old['rejected']},
            'pair_reviews':[review_pair(selected[p['ids'][0]],selected[p['ids'][1]],policy) for p in pairs],
            'candidate_threshold_survey':candidates,'metadata_shortcut_diagnostics':bias,
            'metadata_method':'Train-split category majority; nontrain evaluation, ties alphabetical, per-qubit class-majority fallback. Depth bins fixed at width 5. No tomography model. Correlation, not causation.',
            'evaluation_proposals':{k:{'policy':v,'counts':dict(summaries[k]),'assignment_digest':digests[k].hexdigest(),
               'test_classes_absent_training':sorted(set(summaries[k]['test'])-set(summaries[k]['train']))} for k,v in protocols.items()},
            'duplicate_fixture_benchmark':duplicate_fixture_benchmark(policy),
            'synthetic_catalog_benchmark':synthetic_catalog_benchmark(),
            'production_budget':production_budget(bytes_per_record=old['storage']['parquet_bytes']/old['accepted'],acceptance=3871/4000,
                                    records_per_second=old['accepted']/prior['experiments']['A']['generation_seconds']),
            'coverage_source':'docs/slocc_phase8_audit.json: audit.distributions (previously measured, reverified unchanged)',
            'class_counts':old['class_counts'],'family_counts':old['family_counts'], 'pauli_consistency':old['pauli_consistency']}
    report['candidate_files_unchanged']=before==inventory(root)
    report['original_inventory']=before
    failures=[]
    if not report['candidate_files_unchanged']:failures.append('STORAGE_INTEGRITY')
    if any(p['interpretation']=='D_UNRESOLVED' for p in report['pair_reviews']): failures.append('SCIENTIFIC_INTEGRITY')
    report['assessment']=decision(failures,policy['warnings'])
    report['elapsed_seconds']=time.perf_counter()-start;report['peak_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (ROOT/'docs/slocc_phase8_1_review.json').write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'configs/slocc_evaluation_proposals_v1.json').write_text(json.dumps(report['evaluation_proposals'],indent=2)+'\n')
    fixture=ROOT/'tests/slocc_generation/fixtures/phase8_cross_split_pairs.json';fixture.parent.mkdir(exist_ok=True)
    fixture.write_text(json.dumps(report['pair_reviews'],indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('counts','assessment','elapsed_seconds','peak_rss_mib')},indent=2),flush=True)

if __name__=='__main__': main()
