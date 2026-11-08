"""Single-writer local POSIX Parquet publication with recoverable commit intents.

Commit JSON is the authority; SQLite is a disposable on-disk uniqueness cache.
Never use these filesystem guarantees for object stores or unverified NFS mounts.
"""
from contextlib import contextmanager
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import uuid
import pyarrow as pa
import pyarrow.parquet as pq
from .dataset_schema import validate_record
from .random_generator import canonical_json

class StorageIntegrityError(RuntimeError): pass


def ensure_directory(path: Path) -> None:
    missing=[]; current=path
    while not current.exists():
        missing.append(current); current=current.parent
    for directory in reversed(missing):
        directory.mkdir(exist_ok=True); fsync_directory(directory.parent)


def fsync_directory(path: Path) -> None:
    fd=os.open(path,os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def atomic_json(path: Path, value: dict) -> None:
    """Replace a manifest atomically; failures propagate, never silently ignore fsync."""
    tmp=path.with_name('.'+path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('x') as stream:
        stream.write(canonical_json(value)+'\n'); stream.flush(); os.fsync(stream.fileno())
    os.replace(tmp,path); fsync_directory(path.parent)


def file_sha256(path: Path) -> str:
    digest=sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): digest.update(block)
    return digest.hexdigest()


@contextmanager
def exclusive_lock(path: Path):
    stream=path.open('a+')
    try:
        try: fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc: raise StorageIntegrityError('RUN_LOCKED') from exc
        yield
    finally: stream.close()


def read_commit(path: Path) -> dict:
    entry=read_json(path)
    digest=entry.get('entry_sha256')
    payload={k:v for k,v in entry.items() if k!='entry_sha256'}
    if digest!=sha256(canonical_json(payload).encode()).hexdigest():
        raise StorageIntegrityError('COMMIT_DIGEST_MISMATCH')
    return entry


def read_json(path: Path) -> dict:
    try:
        value=json.loads(path.read_text())
        if not isinstance(value,dict): raise ValueError('Expected JSON object')
        return value
    except (ValueError,OSError) as exc: raise StorageIntegrityError(f'CORRUPT_JSON: {path}') from exc


class StreamingParquetWriter:
    """Bounded record batches; publication at explicit or row-count boundaries.

    A transaction's work metadata is bounded by caller's work-unit chunk. Final
    shards have a durable intent before rename and immutable commit JSON after.
    `fault(stage)` is an optional controlled-crash hook used by recovery tests.
    """
    def __init__(self, output_dir, schema: pa.Schema, *, rows_per_batch=64,
                 rows_per_shard=256, row_group_size=64, fault=None):
        for value in (rows_per_batch,rows_per_shard,row_group_size):
            if type(value) is not int or value<=0: raise ValueError('Positive integer storage sizes required')
        self.root=Path(output_dir); self.schema=schema
        self.n=json.loads(schema.metadata[b'pauli_specification'])['n_qubits']
        self.batch_size=rows_per_batch; self.shard_size=rows_per_shard; self.row_group_size=row_group_size
        self.fault=fault or (lambda stage:None); self.buffer=[]; self.count=0; self.handle=None
        self.max_buffered_records=0; self.sequence=0; self.entered=False

    def __enter__(self):
        ensure_directory(self.root)
        self.lock=exclusive_lock(self.root/'.writer.lock'); self.lock.__enter__()
        self.entered=True
        try:
            self.db=sqlite3.connect(self.root/'.ids.sqlite')
            self.db.execute('CREATE TABLE IF NOT EXISTS ids (sample_id TEXT PRIMARY KEY)')
            self.db.execute('DELETE FROM ids'); self.db.commit()
            self.recover()
        except BaseException:
            if hasattr(self,'db'): self.db.close()
            self.lock.__exit__(None,None,None); self.entered=False; raise
        return self

    def _validate_file(self,path,rows):
        try:
            parquet=pq.ParquetFile(path)
            if parquet.metadata.num_rows!=rows or not parquet.schema_arrow.equals(self.schema,check_metadata=True):
                raise StorageIntegrityError('SHARD_SCHEMA_OR_ROW_COUNT_MISMATCH')
        except (pa.ArrowException,OSError) as exc: raise StorageIntegrityError('INVALID_PARQUET_FOOTER') from exc

    def recover(self):
        # A durable intent plus final shard proves rename completed. An intent
        # without final shard is uncommitted and its work must be generated again.
        for intent in sorted(self.root.glob('shard-*.intent.json')):
            entry=read_commit(intent)
            if entry['filename'] and Path(entry['filename']).name!=entry['filename']:
                raise StorageIntegrityError('INVALID_SHARD_PATH')
            final=self.root/entry['filename'] if entry['filename'] else None
            committed=intent.with_name(intent.name.replace('.intent.json','.commit.json'))
            if final is None or final.exists():
                if final is not None:
                    self._validate_file(final,entry['rows'])
                    if file_sha256(final)!=entry['sha256']: raise StorageIntegrityError('CHECKSUM_MISMATCH')
                if committed.exists() and read_json(committed)!=entry: raise StorageIntegrityError('COMMIT_COLLISION')
                if not committed.exists(): os.rename(intent,committed); fsync_directory(self.root)
                else: intent.unlink()
            else: intent.unlink()
        for tmp in self.root.glob('.shard-*.tmp'): tmp.unlink()
        expected=set()  # one filename per shard, never a sample-ID set
        for commit in sorted(self.root.glob('shard-*.commit.json')):
            entry=read_commit(commit)
            if entry.get('commit_version')!='parquet_commit_v1': raise StorageIntegrityError('INVALID_COMMIT_VERSION')
            self.sequence=max(self.sequence,entry['sequence']+1)
            if entry['filename']:
                name=entry['filename']
                if Path(name).name!=name: raise StorageIntegrityError('INVALID_SHARD_PATH')
                expected.add(name); path=self.root/name
                self._validate_file(path,entry['rows'])
                if file_sha256(path)!=entry['sha256']: raise StorageIntegrityError('CHECKSUM_MISMATCH')
                parquet=pq.ParquetFile(path)
                expected_ids={u['sample_id'] for u in entry['work_units'] if u['accepted']}
                seen_count=0
                for batch in parquet.iter_batches(batch_size=self.batch_size):
                    for row in batch.to_pylist():
                        validate_record(row,self.n)
                        if entry['work_units'] and row['sample_id'] not in expected_ids:
                            raise StorageIntegrityError('WORK_SAMPLE_MISMATCH')
                        seen_count+=1
                        try: self.db.execute('INSERT INTO ids VALUES (?)',(row['sample_id'],))
                        except sqlite3.IntegrityError as exc: raise StorageIntegrityError('DUPLICATE_SAMPLE_ID') from exc
                if entry['work_units'] and seen_count!=len(expected_ids):
                    raise StorageIntegrityError('WORK_SAMPLE_COUNT_MISMATCH')
        if {p.name for p in self.root.glob('*.parquet')}!=expected:
            raise StorageIntegrityError('UNJOURNALED_SHARD')
        self.db.commit()

    def write_record(self,record):
        if not self.entered: raise RuntimeError('Writer requires context manager')
        if self.count==self.shard_size: self.commit()
        validate_record(record,self.n)
        try: self.db.execute('INSERT INTO ids VALUES (?)',(record['sample_id'],))
        except sqlite3.IntegrityError as exc: raise StorageIntegrityError('DUPLICATE_SAMPLE_ID') from exc
        self.buffer.append(record); self.count+=1
        self.max_buffered_records=max(self.max_buffered_records,len(self.buffer))
        if len(self.buffer)>=self.batch_size: self._flush()

    def write_batch(self,records):
        for record in records: self.write_record(record)

    def _flush(self):
        if not self.buffer: return
        if self.handle is None:
            self.tmp=self.root/f'.shard-{self.sequence:012d}.tmp'
            if self.tmp.exists(): raise StorageIntegrityError('TEMP_COLLISION')
            self.handle=pq.ParquetWriter(self.tmp,self.schema,compression='snappy',use_compliant_nested_type=False)
        self.handle.write_table(pa.Table.from_pylist(self.buffer,schema=self.schema),row_group_size=self.row_group_size)
        self.buffer.clear()

    def commit(self,work_units=()):
        if not self.count and not work_units: return None
        self._flush()
        filename=None; digest=None; size=0
        if self.handle is not None:
            self.handle.close(); self.handle=None
            self._validate_file(self.tmp,self.count)
            with self.tmp.open('rb') as stream: os.fsync(stream.fileno())
            digest=file_sha256(self.tmp); size=self.tmp.stat().st_size
            filename=f'shard-{self.sequence:012d}-{digest[:16]}.parquet'
        entry={'commit_version':'parquet_commit_v1','sequence':self.sequence,'filename':filename,
               'rows':self.count,'sha256':digest,'bytes':size,'work_units':list(work_units)}
        entry['entry_sha256']=sha256(canonical_json(entry).encode()).hexdigest()
        intent=self.root/f'shard-{self.sequence:012d}.intent.json'
        commit=self.root/f'shard-{self.sequence:012d}.commit.json'
        if intent.exists() or commit.exists(): raise StorageIntegrityError('COMMIT_COLLISION')
        atomic_json(intent,entry)
        self.fault('before_shard_rename')
        if filename:
            final=self.root/filename
            if final.exists(): raise StorageIntegrityError('SHARD_COLLISION')
            os.rename(self.tmp,final); fsync_directory(self.root)
        self.fault('after_shard_rename')
        os.rename(intent,commit); fsync_directory(self.root)
        self.fault('after_commit')
        self.db.commit(); self.sequence+=1; self.count=0
        return entry

    def __exit__(self,kind,value,traceback):
        try:
            if kind is None: self.commit()
        finally:
            if self.handle is not None: self.handle.close(); self.handle=None
            self.buffer.clear(); self.db.close(); self.entered=False
            self.lock.__exit__(kind,value,traceback)
