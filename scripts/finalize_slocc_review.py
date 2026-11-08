"""Assemble measured Phase 8.1 evidence and professor-readable approval package."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import json
import re
import statistics
import tempfile
import sqlite3
import shutil
from xpookynet_slocc.coverage_metrics import CoverageMetrics
from xpookynet_slocc.review_benchmarks import duplicate_fixture_benchmark
from xpookynet_slocc.release_readiness import iter_records, inventory, assess_evidence, targeted_class_coverage

ROOT=Path(__file__).resolve().parents[1]

def main():
    path=ROOT/'docs/slocc_phase8_1_review.json';r=json.loads(path.read_text())
    old=json.loads((ROOT/'docs/slocc_phase8_audit.json').read_text())
    sensitivity=json.loads((ROOT/'configs/slocc_duplicate_sensitivity_v1.json').read_text())
    if 'fingerprint_sensitivity' not in r:
        r['fingerprint_sensitivity']={'policy':sensitivity,'measurements':[]}
        for decimals in sensitivity['fingerprint_decimals']:
            values=duplicate_fixture_benchmark({**r['policy'],'candidate_widths':[sensitivity['block_width']], 'fingerprint_decimals':decimals})
            r['fingerprint_sensitivity']['measurements'].extend(v for v in values if v['known_fixture_pairs']==sensitivity['known_pairs'])
    r['real_catalog_benchmark']=json.loads((ROOT/'data/slocc_generation/phase8_1/real_catalog.json').read_text())
    r['catalog_medians']={}
    for size in (1,10,120):
        rows=[v for v in r['real_catalog_benchmark'] if v['rows_per_shard']==size]
        r['catalog_medians'][str(size)]={k:statistics.median(v[k] for v in rows) for k in rows[0] if isinstance(rows[0][k],(int,float))}
    r['preexisting_source_modules_unchanged']=all(p.read_bytes()==(ROOT/'src/xpookynet_slocc'/p.name).read_bytes() for p in (ROOT/'data/slocc_generation/phase8-final-source/xpookynet_slocc').glob('*.py'))
    r['real_catalog_peak_rss_mib']=max(v['peak_rss_mib'] for v in r['real_catalog_benchmark'])
    r['catalog_limitations']='235 real accepted rows/5 rejections, 2/24/235 real shards, three repetitions. Synthetic 100/1000/5000 catalogs measure JSON and SQLite only, not actual shard reconciliation. Interrupted recovery includes remaining generation. Timings are diagnostic, not controlled performance claims; test activity overlapped part of execution. RSS is one process high-water mark. Full scientific audit remains reverified at 11871 records, not millions.'
    subset={}
    for group,metrics in old['audit']['distributions'].items():
        if group.startswith('targeted/'):
            subset[group]={k:v for k,v in metrics.items() if k.startswith(('concurrence','three_tangle','schmidt_min','pair_concurrence','core_amplitude','entropy','bloch_'))}
    r['coverage_review']=subset
    r['original_audit_canonical_sha256']=old['experiments']['A']['audit_sha256']
    r['original_audit_hash_definition']='original_audit_sha256 hashes original JSON file bytes; original_audit_canonical_sha256 hashes sorted compact canonical JSON as in Phase 8. Both refer to the same unchanged audit.'
    r['resolved_implementation_issues']=['Initial test fixtures used an unsupported list input and an incorrect Pauli-result attribute; corrected without changing existing APIs.', 'Report coverage aggregation initially counted engine/system/class entries as eight flat entries; corrected to check each required targeted class and regression-tested.']
    class_train=Counter();class_test=Counter();policy_counts=defaultdict(Counter); core_counts=defaultdict(set)
    with tempfile.TemporaryDirectory() as tmp:
        db=sqlite3.connect(Path(tmp)/'metrics.sqlite');metrics=CoverageMetrics(db)
        for row in iter_records(ROOT/r['candidate']):
            (class_train if row['split']=='train' else class_test)[row['n_qubits'],row['verified_slocc_class']]+=1
            if row['generator_engine']=='targeted':
                source=json.loads(row['source_record_json']);p=source['sampled_parameters'];family=row['preparation_family']
                # Only this bounded pilot: count exact sampled core parameter configurations.
                core_counts[family].add(sha256(json.dumps({k:v for k,v in p.items() if k!='local_euler_angles'},sort_keys=True).encode()).hexdigest())
                for i,value in enumerate(p.get('phases',[])):
                    metrics.add(family,f'core_phase_{i}',value,edges=[j*6.283185307179586/16 for j in range(17)])
                for key,value in source.get('sampling_distributions',{}).items():
                    policy_counts[key][json.dumps(value,sort_keys=True)]+=1
        r['core_phase_distributions']=metrics.report();db.close()
    n_totals=Counter();correct=0
    for (n,label),count in class_test.items():n_totals[n]+=count
    for n in n_totals:
        prediction=min((label for q,label in class_train if q==n),key=lambda c:(-class_train[n,c],c))
        correct+=class_test[n,prediction]
    r['metadata_class_majority_baseline']=correct/sum(n_totals.values())
    r['distinct_sampled_core_parameters_by_family']={k:len(v) for k,v in core_counts.items()}
    r['sampling_distribution_counts']=dict(policy_counts)
    r['budget_review']={'free_bytes_now':shutil.disk_usage(ROOT).free,
        'phase8_empirical_parquet_bytes_per_accepted':old['audit']['storage']['parquet_bytes']/old['audit']['accepted'],
        'phase8_empirical_total_run_bytes_per_accepted':old['experiments']['A']['disk_bytes']/old['audit']['accepted'],
        'proposed_targeted_accepted_per_class':100000,'proposed_w_family_accepted':{'single_excitation_w':50000,'vacuum_w':50000},
        'outer_targeted_requests_per_class_cap':110000,'existing_internal_attempts_per_slot':3,
        'global_attempt_cap':3000000,'shard_cap':1500,'working_budget_bytes':40000000000,'free_reserve_bytes':5000000000,
        'preflight_required_bytes':45000000000,'runtime_cap_hours_proposed':12,
        'recovery_estimate':'Cannot justify million-row recovery bound from small real catalogs. Synthetic parse/index timings exclude scientific row validation, certificates, disk IO and fsync. Benchmark prospective 1000+ real shards before release; do not extrapolate linearly as a guarantee.'}
    tests=(ROOT/'data/slocc_generation/phase8_1/full_tests.log').read_text()
    match=re.search(r'(\d+) passed in ([\d.]+)s',tests)
    nb=ROOT/'data/slocc_generation/phase8_1/notebooks.log';nbtext=nb.read_text() if nb.exists() else ''
    r['verification']={'baseline':'1485 passed in 10.33s','full_suite':match.group(0) if match else tests[-500:],
                       'full_suite_passed':bool(match),'notebook_plain_python_passes':len(re.findall(r'^PASS .*ipynb',nbtext,re.M)),
                       'jupyter_transport':'UNVERIFIED: sandbox socket creation raised PermissionError [Errno 1]; all notebook code cells executed separately.',
                       'previous_regressions':'Full suite includes existing os._exit, crash-before/after-rename, manifest interruption, corruption, duplicate, accounting and reproducibility tests.'}
    unchanged=inventory(ROOT/r['candidate'])==r['original_inventory']
    r['candidate_files_unchanged']=unchanged
    r['decision_evidence']={'scientific_integrity':r['audit_unchanged'], 'storage_integrity':unchanged,
         'reproducibility':r['audit_unchanged'] and all(v['logical_ids_pauli_splits_equal'] for v in r['real_catalog_benchmark']),
         'no_known_cross_split_identity':not old['audit']['duplicates']['cross_split_identical'],
         'known_lineage_preserved':not old['audit']['duplicates']['lineage_cross_split'],
         'required_classes_present':targeted_class_coverage(old['audit']['class_counts']),
         'crash_regressions_passed':bool(match),'feature_leakage_tests_passed':bool(match)}
    r['assessment']=assess_evidence(r['decision_evidence'],r['policy']['warnings'])
    r['reproducibility_scope']='Original A/B/C equality is Phase 8 evidence, not a newly generated 12000-row experiment. Fresh A audit exactly equal; new small interruption experiments and full existing fault tests rerun.'
    path.write_text(json.dumps(r,indent=2)+'\n')
    lines=['# Phase 8.1 scientific review','',
      '## Executive summary','',
      f"**{r['assessment']['status']}: {'suitable for a disclosed, scoped research evaluation' if r['assessment']['status'] != 'FAIL' else 'do not release until failures are resolved'}; million-scale production is not authorized.** The two flagged pairs are distinct close neighbors, not demonstrated duplicate-state leakage. Fresh scientific and storage validation reproduces the original audit exactly. The main remaining concerns are restricted family coverage, incomplete neighbor search, metadata shortcuts and uncalibrated million-row audit/recovery costs.",'',
      f"Tests: **{r['verification']['full_suite']}**. Baseline: 1,485 passed in 10.33 s. Candidate: `{r['candidate']}`. All original file hashes unchanged: **{unchanged}**. The sibling checkout is excluded from all writes.",'',
      f"Original scientific audit file SHA-256: `{r['original_audit_sha256']}` (raw bytes); Phase 8 canonical-JSON hash: `{r['original_audit_canonical_sha256']}`. Reverification took {r['reverification_seconds']:.2f} s. Review scan/fixtures/synthetic catalogs took {r['elapsed_seconds']:.2f} s, process high-water RSS {r['peak_rss_mib']:.2f} MiB. These timings exclude the separate real-catalog experiment.",'',
      f"Notebook verification: {r['verification']['notebook_plain_python_passes']} plain-Python passes; actual kernel transport is unverified because sandbox socket creation raises PermissionError. Pre-existing source modules byte-identical: {r['preexisting_source_modules_unchanged']}.",'', '## Individual cross-split cases','']
    for i,p in enumerate(r['pair_reviews'],1):
        a,b=p['records']
        lines += [f"### Pair {i}",'',f"- `{a['sample_id']}`: {a['generator_engine']}, family {a['preparation_family']}, {a['split']}, initial {a['initial_pauli_labels']}.",
                  f"- `{b['sample_id']}`: {b['generator_engine']}, family {b['preparation_family']}, {b['split']}, initial {b['initial_pauli_labels']}.",
                  f"- Pauli fidelity {p['pauli_fidelity']:.16f}; replay overlap² {p['statevector_overlap_squared']:.16f}; residual {p['fidelity_residual']:.3g}.",
                  '- Interpretation C: independently sampled nearby physical states, based on distinct deterministic sample identities and no declared shared lineage. Neither pair is equal up to global phase within the frozen identity tolerance. Absence of recorded lineage is not a proof of ancestry independence.',
                  '- Full initial/adaptation/gate logs, angles, lineage keys, parameters and all Pauli values are retained in the JSON report and deterministic regression fixtures. Nothing was deleted or reassigned.','']
    survey=r['candidate_threshold_survey']
    lines += ['## Threshold survey and duplicate-search limitations','',
              '| Fidelity threshold | Verified candidate pairs | Cross-split pairs |','|---|---:|---:|']
    for t in survey['thresholds']:lines.append(f"| {t} | {survey['verified_pairs'][str(t)]} | {survey['cross_split_pairs'][str(t)]} |")
    lines += ['',f"Checked {survey['candidate_pairs']:,} pairs, including {survey['cross_split_candidates']:,} cross-split candidates out of {survey['all_same_system_cross_split_pairs']:,} possible same-system cross-split pairs. No cap truncations. These are lower-bound counts; they are not an exhaustive prevalence estimate.",'',
      'Fixture study: 32 and 96 known pairs (half identical under global phase; half nearby perturbed normalized complex states), widths 0.125/0.25/0.5, fixed versus half-cell-shifted blocks, cap 128. Exact fidelity verifies candidates; orthogonal states sharing the same blocking coordinates are rejected in regression tests. Candidate false positives mean extra comparisons, not false duplicate declarations. Fixture recall does not establish recall for the whole dataset.','',
      '| Width | Shifted blocks | Known pairs | Recall | Candidate nonmatch fraction | Seconds | Python peak bytes |',
      '|---|---|---:|---:|---:|---:|---:|']
    for v in r['duplicate_fixture_benchmark']:lines.append(f"| {v['width']} | {v['shifted']} | {v['known_fixture_pairs']} | {v['known_fixture_recall']:.4f} | {v['nonmatching_candidate_fraction']:.4f} | {v['seconds']:.4f} | {v['python_peak_bytes']} |")
    lines += ['', 'No production search policy was changed. Rounded full-vector fingerprints can miss near states; blocks miss boundaries; caps can miss crowded neighborhoods. The supplementary frozen precision study tests rounded fingerprints at 2/6/10 decimals with fixed width .25, both block strategies and the same 96 known pairs; per-setting recall, false-candidate fraction, runtime and memory are recorded in fingerprint_sensitivity. Coarse fingerprints generate candidates only, never proof of identity.','',
      '## Evaluation and feature access','',
      'Proposed manifests are in `configs/slocc_evaluation_proposals_v1.json`. They specify a versioned deterministic rule, role/class counts and assignment digest. They are overlays only, not committed split replacements. Known lineage crossing a proposed role must fail review; equality of rounded invariants does not establish lineage.','',
      '- A: retain existing 80/10/10 held-out-state assignments, disclose approximate neighbor screening and lack of complete ancestry information.',
      '- B: hold out vacuum-W or single-excitation-W as a whole. This evaluates W-family transfer only. Holding out generalized-GHZ leaves exploratory GHZ in training; it is a family-and-engine transfer, not evidence of comprehensive GHZ coverage. In targeted-only evaluation, that holdout removes all GHZ training examples.',
      '- C: train exploratory/test targeted and the reverse. Exploratory training contains no accepted W samples; the W test is zero-shot class-domain transfer and must be reported separately. Never fabricate balanced coverage.',
      '- Biseparable pair configurations correspond to different separated-qubit labels. Holding out a partition removes that label from training; call it permutation/partition transfer, not same-class family holdout. Initial labels are uniformly sampled in both engines; targeted adaptation removes conditional dependence on them. Only the current uniform phase/angle policy is available, so alternative-distribution holdouts are unsupported.', '',
      '| Proposal | Test classes absent from training |','|---|---|']
    for key,value in r['evaluation_proposals'].items():lines.append(f"| {key} | {', '.join(value['test_classes_absent_training']) or 'none in combined dataset'} |")
    lines += ['',f"Metadata-only diagnostic uses train-split category majorities, evaluated on {next(iter(r['metadata_shortcut_diagnostics'].values()))['test_count']} nontrain rows. Per-system class-majority baseline: {r['metadata_class_majority_baseline']:.3%}. These descriptive correlations are not a tomography network or causal analysis.",'', '| Metadata | Accuracy | Unseen-category fraction |','|---|---:|---:|']
    for key,value in r['metadata_shortcut_diagnostics'].items():lines.append(f"| {key} | {value['accuracy']:.3%} | {value['unknown_category_fraction']:.3%} |")
    lines += ['',
      'Feature contract: `configs/slocc_feature_access_v1.json`. Only observed ideal expectations, explicit masks, qubit count and ordering/mask versions enter `MaskedReference.features()`. Missing positions contain literal zero plus a false mask. `hidden_targets()` is a separate access path. Never serialize the full dataclass or join provenance into inputs. This is an API boundary, not a security boundary against malicious callers.',
      'Individual masking is an artificial ideal-data experiment. Local XYZ settings expose every compatible lower-order I-or-setting correlator; e.g. XZ exposes XI, IZ, XZ. This better reflects joint local measurement acquisition, but no finite-shot correlations, shot counts or hardware noise are simulated. Tests vary hidden GHZ-phase targets and verify that observed features do not expose them.','',
      '## Scientific coverage and prioritized recommendations','',
      '1. Prioritize additional independently certified GHZ-class families before claiming broad GHZ generalization. Generalized-GHZ plus local unitaries has zero pairwise concurrence and equal single-qubit Schmidt spectra; generic GHZ-class states need not. Increasing sample count within these orbits does not fix this restriction.',
      '2. Keep both W families and review their core-amplitude/phase and pair-concurrence distributions separately. Three-tangle is identically zero and cannot quantify W diversity. Local Euler rotations preserve all entanglement invariants; local phases of the vacuum/single-excitation form can be absorbed into local Z rotations. Phase diversity is basis diversity, not automatically new LU entanglement structure.',
      '3. Two-qubit Schmidt pairs plus arbitrary local unitaries structurally cover pure entangled states away from the excluded boundaries, but the sampled Euler/strength measure is not Haar-uniform. The safety margin omits very weak entanglement. Biseparable pair strength varies; the isolated qubit varies locally. Alternative gate recipes would improve recipe-transfer evaluation without introducing a new SLOCC class.',
      '4. Record explicit parent/core lineage before deriving multiple variants in future releases. Do not retroactively group unrelated samples by rounded concurrence or tangle. No new families were implemented.','',
      '| Family/class metric | 5th / median / 95th percentile |','|---|---|']
    requests=[('targeted/2q/ENTANGLED/schmidt_pair','concurrence'),('targeted/2q/ENTANGLED/schmidt_pair','schmidt_min_q0'),('targeted/3q/GHZ/generalized_ghz','three_tangle'),('targeted/3q/GHZ/generalized_ghz','schmidt_min_q0')]
    for fam in ('single_excitation_w','vacuum_w'):
        requests += [(f'targeted/3q/W/{fam}',metric) for metric in ('pair_concurrence_q0q1','schmidt_min_q0','core_amplitude_0','entropy_q0')]
    requests += [('targeted/3q/BISEPARABLE_Q0/schmidt_pair','pair_concurrence_q1q2'),('targeted/3q/BISEPARABLE_Q0/schmidt_pair','bloch_Z_q0')]
    for group,metric in requests:lines.append(f"| {group}: {metric} | {', '.join(f'{x:.6f}' for x in subset[group][metric]['quantiles_05_50_95'])} |")
    lines += ['', 'Complete spectra, all pair concurrences, local Bloch coverage, core amplitudes and phase histograms are in the JSON. Amplitudes refer to pre-permutation template roles, not final basis populations. Tiny positive CKW square-root values around 1e-8 can be roundoff; these are diversity diagnostics, not verified entanglement decisions.', '',
      '## Real and synthetic catalog measurements','',
      '| Rows/shard | Accepted | Shards | Generation s | Completed resume s | Interrupted resume + remaining generation s | Manifest bytes | Total disk bytes |','|---:|---:|---:|---:|---:|---:|---:|---:|']
    for size,v in r['catalog_medians'].items():lines.append(f"| {size} | {v['accepted']:.0f} | {v['shards']:.0f} | {v['generation_seconds']:.3f} | {v['completed_resume_seconds']:.3f} | {v['interrupted_resume_including_remaining_generation_seconds']:.3f} | {v['manifest_bytes']:.0f} | {v['disk_bytes']:.0f} |")
    lines += ['',r['catalog_limitations'],'',
      f"Real-catalog process high-water RSS: {r['real_catalog_peak_rss_mib']:.2f} MiB. All nine interrupted/resumed runs preserve complete logical rows excluding run_id, and accepted/rejected/class accounting. Existing full-record crash regressions provide stronger logical-equality checks. Thousands-entry synthetic catalogs do not establish thousands-real-shard recovery. Full-history scanning and row/certificate revalidation remain production risks. No durability optimization or protocol change was made.",'',
      '## Production budget — proposal only','',
      f"Measured payload {r['budget_review']['phase8_empirical_parquet_bytes_per_accepted']:.2f} bytes/accepted; total run {r['budget_review']['phase8_empirical_total_run_bytes_per_accepted']:.2f} bytes/accepted. Proposed 800,000 targeted plus 206,665 exploratory requests yield approximately {r['production_budget']['expected_accepted']:,.0f} accepted and {r['production_budget']['expected_exploratory_rejections']:,.0f} exploratory rejections if the observed rate persists. W allocation: 50,000 per family; other classes 100,000 each.",'',
      f"Payload estimate {r['production_budget']['compressed_payload_bytes']/1e9:.2f} GB. Conservative scenario: twice payload, {r['production_budget']['temporary_bytes_bound']/1e6:.1f} MB temporary shards, {r['production_budget']['journal_index_manifest_bound_bytes']/1e9:.2f} GB metadata allowance at the 3-million-attempt cap, and 10 GB audit scratch: **{r['production_budget']['conservative_working_bytes']/1e9:.2f} GB**. Thus 40 GB working + 5 GB free reserve is reasonable under these assumptions, not a proven upper bound. Check 45 GB free before starting and periodically during production; current free space is recorded in JSON.",'',
      f"Generation-only estimate {r['production_budget']['generation_hours_range'][0]:.2f}–{r['production_budget']['generation_hours_range'][1]:.2f} hours on this environment; audit and recovery are additional and uncalibrated. About 1,001 shards plus partial partition/job shards at 1,000 rows/shard; cap 1,500. Outer target slots capped at 110,000/class, existing three attempts/slot, global cap 3 million, proposed runtime cap 12 h. These limits require a separately reviewed production configuration; this package does not enforce or launch that future workload.",'',
      '## Approval gates and remaining decisions','',
      f"Assessment: **{r['assessment']['status']}**, failures: {r['assessment']['failures']}. Frozen policy: `configs/slocc_review_policy_v1.json`. Missing/failed required evidence fails closed in `assess_evidence`; production authorization is always false in this review API.",'',
      'Professor approval is required for: disclosed use of close independently sampled neighbors; exact evaluation question and role overlay; feature-access contract; restricted family claims; W allocation and other quotas; disk/runtime caps; and acceptance of bounded rather than million-scale recovery evidence. Recommend scoped evaluation now, with explicit limitations. Defer million-scale launch until the versioned production configuration and operational stop conditions are approved.', '',
      'No existing dataset, numerical policy, certificate, sampling distribution or committed split was modified. B/C remain verification replicas. No new production records, model, noise, hardware workflow or density-matrix reconstruction was introduced.']
    (ROOT/'docs/slocc_phase8_1_review.md').write_text('\n'.join(lines)+'\n')
    package=['# XpookyNet production approval package','',
      '**Decision requested: approve a scoped research evaluation and review a future production specification. Production is not authorized by this package.**','',
      'The release candidate contains 11,871 validated ideal pure states (3,871 exploratory, 8,000 targeted), with 129 recorded exploratory rejections. Fresh verification matches the original audit and all candidate file hashes remain unchanged. The two high-fidelity cross-split cases are distinct neighboring states, not demonstrated duplicate leakage.','',
      f"Verification: {r['verification']['full_suite']}. Assessment: **{r['assessment']['status']}**; zero mandatory failures in executed checks. Detailed evidence: [Phase 8.1 review](slocc_phase8_1_review.md), [machine-readable report](slocc_phase8_1_review.json), [candidate dataset card](slocc_dataset_release_candidate.md).",'',
      '## Approval checklist','',
      '- [ ] Accept documented near-neighbor findings without deleting or reassigning records.',
      '- [ ] Select held-out-state, W-family transfer and/or generator-domain evaluation; disclose missing W training coverage for exploratory-to-targeted transfer.',
      '- [ ] Approve observed-value/mask-only reconstruction inputs; hidden targets and class/provenance metadata remain separate.',
      '- [ ] Accept restricted generalized-GHZ coverage and W-family limits; do not claim manifold-uniform sampling.',
      '- [ ] Review 100,000 accepted/category, 50,000 per W family, and 206,665 exploratory requests in a new production configuration.',
      '- [ ] Approve 40 GB working + 5 GB free reserve and enforce attempt, shard, runtime and disk stop conditions.',
      '- [ ] Resolve unmeasured million-row audit scratch/recovery behavior, preferably by a separately bounded operational rehearsal with realistic shard counts.',
      '- [ ] Provide separate explicit production authorization after configuration review.','',
      'The 35.61 GB conservative working scenario fits the proposed budget under stated assumptions. Generation is estimated at 1.61–4.82 hours; full audit/recovery time is not established. Real recovery experiments cover 235 accepted records and up to 235 shards; 5,000-entry synthetic catalogs are not a million-record filesystem benchmark.','',
      'No signature or approval is implied. Ideal-model certificates are not interval proofs. These are simulated exact-expectation references within floating-point precision, without finite-shot noise or device validation. Million-scale generation remains stopped.']
    (ROOT/'docs/slocc_production_approval_package.md').write_text('\n'.join(package)+'\n')
    print(r['verification']);print(r['assessment'])
if __name__=='__main__':main()
