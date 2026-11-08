"""Small reproducible CPU experiments; no production workload launched on import."""
from functools import lru_cache
import statistics
from time import perf_counter_ns
import numpy as np
from .observables import pauli_labels, compute_pauli_expectations
from .fast_observables import bitmask_values, bitmask_batch_values, compute_fast_pauli_expectations

PARITY_ATOL=256*np.finfo(np.float64).eps  # <=8-term complex reductions, conservative roundoff budget


@lru_cache(maxsize=2)
def dense_paulis(n):
    matrices={'I':np.eye(2),'X':np.array([[0,1],[1,0]]),'Y':np.array([[0,-1j],[1j,0]]),'Z':np.diag([1,-1])}
    result=[]
    for label in pauli_labels(n):
        value=np.array([[1]],complex)
        for symbol in label: value=np.kron(value,matrices[symbol])
        result.append(value)
    array=np.array(result); array.setflags(write=False); return array


def dense_values(state,n): return np.einsum('i,pij,j->p',state.conj(),dense_paulis(n),state,optimize=False)


def dispersion(values):
    return {'median':statistics.median(values),'min':min(values),'max':max(values),'pstdev':statistics.pstdev(values),'observations':values}


def benchmark_observables(repetitions=5, samples=64):
    """Warm caches first; total validated calls and raw arithmetic timed separately."""
    rng=np.random.default_rng(20261107); report={}
    for n in (2,3):
        states=rng.normal(size=(samples,2**n))+1j*rng.normal(size=(samples,2**n))
        states/=np.linalg.norm(states,axis=1)[:,None]
        strategies={'qiskit_validated':lambda s:compute_pauli_expectations(s),
                    'bitmask_validated':lambda s:compute_fast_pauli_expectations(s),
                    'dense_raw':lambda s:dense_values(s,n),'bitmask_raw':lambda s:bitmask_values(s,n)}
        times={}
        for name,function in strategies.items():
            function(states[0]); observations=[]
            for _ in range(repetitions):
                start=perf_counter_ns()
                for state in states: function(state)
                observations.append((perf_counter_ns()-start)/samples)
            times[name]=dispersion(observations)
        bitmask_batch_values(states,n); observations=[]
        for _ in range(repetitions):
            start=perf_counter_ns(); bitmask_batch_values(states,n); observations.append((perf_counter_ns()-start)/samples)
        times['bitmask_batch_raw']=dispersion(observations)
        errors=[]; dense_errors=[]; residuals=[]; imaginary=[]
        for state in states:
            reference=compute_pauli_expectations(state); fast=compute_fast_pauli_expectations(state)
            errors.extend((reference.expectations-fast.expectations).tolist())
            dense_errors.extend((dense_values(state,n).real-fast.expectations).tolist())
            residuals.append(abs(fast.squared_expectation_sum-(2**n-1))); imaginary.append(fast.maximum_imaginary_residual)
        report[str(n)]={'nanoseconds_per_vector':times,'validated_speedup':times['qiskit_validated']['median']/times['bitmask_validated']['median'],
            'max_component_error':float(np.max(np.abs(errors))),'rms_component_error':float(np.sqrt(np.mean(np.square(errors)))),
            'max_dense_error':float(np.max(np.abs(dense_errors))),'max_squared_sum_residual':max(residuals),'max_imaginary_residual':max(imaginary)}
    return {'seed':20261107,'samples_per_system':samples,'repetitions':repetitions,'warmup':'one call per strategy, excluded',
            'tolerance':PARITY_ATOL,'systems':report,'notes':'Raw kernels omit input/output validation. Batch throughput is not single-vector latency. Timings include Python dispatch.'}


def compare_pipeline_backends(config):
    """Compare every requested pilot state; never filter decision disagreements."""
    from collections import Counter
    from .dataset_pipeline import _generate
    differences=[]; maximum=0.; squared=0.; components=0; accepted=0; rejected=0
    for job in config['jobs']:
        achieved=0
        for offset in range(job['max_requests']):
            if job['engine']=='targeted' and achieved>=job['count']: break
            index=job['start_index']+offset*job.get('index_step',1)
            reference=_generate(job,config['master_seed'],index,Counter())
            fast=_generate({**job,'_execution_backend':{'statevector_backend':'qiskit','observables_backend':'bitmask'}},config['master_seed'],index,Counter())
            a,ca,pa,aa,*_=reference; b,cb,pb,ab,*_=fast
            reasons=[]
            if ca.to_record()!=cb.to_record() or aa!=ab: reasons.append('decision_or_certificate')
            ar={k:v for k,v in a.record.items() if k!='pauli_reference'}
            br={k:v for k,v in b.record.items() if k!='pauli_reference'}
            if ar!=br or a.circuit.metadata!=b.circuit.metadata: reasons.append('circuit_metadata')
            if not np.array_equal(a.statevector.data,b.statevector.data): reasons.append('statevector')
            if aa and ab:
                error=pa.expectations-pb.expectations; maximum=max(maximum,float(np.max(np.abs(error))))
                squared+=float(error@error); components+=len(error)
                if np.max(np.abs(error))>PARITY_ATOL: reasons.append('pauli')
            if reasons: differences.append({'sample_id':a.record['sample_id'],'reasons':reasons,'reference':ca.to_record(),'optimized':cb.to_record()})
            accepted+=int(aa); rejected+=int(not aa); achieved+=int(aa)
    return {'accepted':accepted,'rejected':rejected,'differences':differences,'max_pauli_error':maximum,
            'rms_pauli_error':float(np.sqrt(squared/components)),'components_compared':components,
            'statevector_policy':'same authoritative Qiskit simulation; bitwise identity checked',
            'classification_policy':'complete result and certificate dictionaries checked exactly'}


def benchmark_storage_primitives(repetitions=3, rows=32):
    """Bounded conversion/compression experiment; all outputs temporary."""
    import os
    from pathlib import Path
    import tempfile
    import pyarrow as pa
    import pyarrow.parquet as pq
    from .dataset_schema import dataset_schema,adapt_sample
    from .targeted_generator import TargetedSamplingConfig,generate_targeted_sample
    from .parquet_writer import file_sha256
    records=[adapt_sample(generate_targeted_sample(TargetedSamplingConfig(3,'W'),42,i),run_id='micro') for i in range(rows)]
    schema=dataset_schema(3); conversion=[]
    for _ in range(repetitions):
        start=perf_counter_ns(); table=pa.Table.from_pylist(records,schema=schema); conversion.append(perf_counter_ns()-start)
    codecs={}
    with tempfile.TemporaryDirectory(prefix='slocc-codec-') as directory:
        for codec in ('NONE','snappy','zstd'):
            measurements=[]
            for i in range(repetitions):
                path=Path(directory)/f'{codec}-{i}.parquet'
                start=perf_counter_ns(); pq.write_table(table,path,compression=codec,use_compliant_nested_type=False,row_group_size=16); written=perf_counter_ns()-start
                start=perf_counter_ns(); metadata=pq.ParquetFile(path); assert metadata.schema_arrow.equals(schema,check_metadata=True); footer=perf_counter_ns()-start
                start=perf_counter_ns()
                with path.open('rb') as stream: os.fsync(stream.fileno())
                sync=perf_counter_ns()-start
                start=perf_counter_ns(); file_sha256(path); checksum=perf_counter_ns()-start
                measurements.append({'write_ns':written,'footer_ns':footer,'file_fsync_ns':sync,'checksum_ns':checksum,'bytes':path.stat().st_size})
            codecs[codec]=measurements
    return {'rows':rows,'repetitions':repetitions,'arrow_conversion_ns':dispersion(conversion),'compression':codecs,
            'notes':'Raw temporary Parquet microbenchmark, not a change to production Snappy or commit/fsync policy. Cache and filesystem affect latency.'}
