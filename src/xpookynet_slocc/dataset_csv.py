"""Explicitly bounded diagnostic CSV export of committed Parquet shards."""
import csv
import json
from pathlib import Path
import pyarrow.parquet as pq
from .observables import pauli_labels


def export_small_csv(shards, destination, *, max_rows: int) -> int:
    if type(max_rows) is not int or not 0<max_rows<=10000:
        raise ValueError('Diagnostic CSV limit must be 1..10000 rows')
    paths=[Path(p) for p in shards]
    files=[pq.ParquetFile(p) for p in paths]
    count=sum(f.metadata.num_rows for f in files)
    if count>max_rows: raise ValueError('CSV row limit exceeded')
    if not files: raise ValueError('No shards supplied')
    schema=files[0].schema_arrow
    if any(not f.schema_arrow.equals(schema,check_metadata=True) for f in files): raise ValueError('CSV requires one qubit schema')
    n=json.loads(schema.metadata[b'pauli_specification'])['n_qubits']
    labels=pauli_labels(n); fields=[k for k in schema.names if k!='pauli_expectations']+list(labels)
    with Path(destination).open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader()
        for f in files:
            for batch in f.iter_batches(batch_size=min(64,max_rows)):
                for row in batch.to_pylist():
                    values=row.pop('pauli_expectations'); row.update(zip(labels,values))
                    writer.writerow({k:json.dumps(v,separators=(',',':')) if isinstance(v,(list,dict)) else v for k,v in row.items()})
    return count
