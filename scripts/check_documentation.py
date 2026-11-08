"""Lightweight knowledge-base validation; optional bounded executable examples.

No scientific source or frozen output is modified. Mermaid checks are lexical,
not rendering. Existing historical documentation is retained, not rewritten.
"""
import argparse
from collections import Counter
import contextlib
import io
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
AREAS=('architecture','research','mathematics','user-guide','developer','validation','professor')

def documents():
    return [ROOT/'README.md',ROOT/'CONTRIBUTING.md',ROOT/'CHANGELOG.md',ROOT/'docs/index.md'] + sorted(p for area in AREAS for p in (ROOT/'docs'/area).glob('*.md'))

def blocks(text):
    return re.findall(r'^```([^\n]*)\n(.*?)^```\s*$',text,re.M|re.S)

def check_static():
    from xpookynet_slocc.cli import parser
    counts={'documents':0,'relative_links':0,'python_blocks':0,'shell_blocks':0,'cli_syntax_examples':0,'mermaid_blocks':0}
    failures=[]
    index=(ROOT/'docs/index.md').read_text()
    for path in documents():
        text=path.read_text();counts['documents']+=1
        if text.count('```')%2:failures.append(f'{path}: unmatched code fence')
        plain=re.sub(r'^```.*?^```\s*$','',text,flags=re.M|re.S)
        headings=Counter(re.findall(r'^#{1,6} (.*)$',plain,re.M))
        for heading,n in headings.items():
            if n>1:failures.append(f'{path}: duplicate section heading {heading}')
        width=None
        for line in plain.splitlines():
            if line.startswith('|'):
                actual=len(re.findall(r'(?<!\\)\|',line))
                if width is not None and actual!=width:failures.append(f'{path}: inconsistent Markdown table columns')
                width=actual
            else:width=None
        for target in re.findall(r'\]\(([^)]+)\)',plain):
            target=target.split('#',1)[0]
            if not target or re.match(r'[a-z]+:',target):continue
            target=unquote(target.strip('<>'))
            counts['relative_links']+=1
            if not (path.parent/target).exists():failures.append(f'{path.relative_to(ROOT)}: missing {target}')
        if path.parent.name in AREAS and str(path.relative_to(ROOT/'docs')) not in index:
            failures.append(f'{path.name}: missing index entry')
        for lang,code in blocks(text):
            if lang=='python':
                counts['python_blocks']+=1
                try:ast.parse(code)
                except SyntaxError as exc:failures.append(f'{path}: {exc}')
            elif lang=='bash':
                counts['shell_blocks']+=1
                result=subprocess.run(['bash','-n'],input=code,text=True,capture_output=True)
                if result.returncode:failures.append(f'{path}: shell syntax {result.stderr}')
                for line in code.splitlines():
                    if line.startswith('xpookynet-slocc '):
                        counts['cli_syntax_examples']+=1
                        try:
                            with contextlib.redirect_stdout(io.StringIO()):
                                parser().parse_args(shlex.split(line)[1:])
                        except SystemExit as exc:
                            if exc.code!=0:failures.append(f'{path}: CLI syntax {line}')
            elif lang=='mermaid':
                counts['mermaid_blocks']+=1
                if not code.startswith(('flowchart ','sequenceDiagram')):failures.append(f'{path}: unsupported Mermaid declaration')
                if code.count('[')!=code.count(']') or code.count('{')!=code.count('}'):
                    failures.append(f'{path}: unbalanced Mermaid labels')
        # Check module path mentions, including those not formatted as links.
        for name in set(re.findall(r'xpookynet_slocc\.([a-z_]+)',text)):
            if name not in ('__version__','__file__') and not (ROOT/'src/xpookynet_slocc'/f'{name}.py').exists():failures.append(f'{path}: unknown module {name}')
    from xpookynet_slocc import __version__
    if __version__!='1.0.0rc1':failures.append('Unexpected package version; documentation requires reviewed update')
    inventory=(ROOT/'docs/architecture/module_reference.md').read_text()
    for module in (ROOT/'src/xpookynet_slocc').glob('*.py'):
        if f'## `{module.stem}`' not in inventory:failures.append('Missing module '+module.stem)
    return counts,failures

def execute(cli=None):
    env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'MPLBACKEND':'Agg'}
    checked=0
    with tempfile.TemporaryDirectory(prefix='slocc-doc-python-') as tmp:
        for path in documents():
            for lang,code in blocks(path.read_text()):
                if lang=='python':
                    subprocess.run([sys.executable,'-c',code],cwd=tmp,env=env,check=True,timeout=60,capture_output=True)
                    checked+=1
    subprocess.run([sys.executable,str(ROOT/'scripts/document_computed_examples.py'),'--check'],env=env,check=True,timeout=60)
    command=[cli] if cli else [sys.executable,'-m','xpookynet_slocc.cli']
    cli_env={**env}
    if cli:cli_env.pop('PYTHONPATH',None)
    with tempfile.TemporaryDirectory(prefix='slocc-doc-cli-') as tmp:
        tmp=Path(tmp)
        config=ROOT/'src/xpookynet_slocc/examples/mixed_source.json'
        (tmp/'example.json').write_bytes(config.read_bytes())
        def call(*args):
            result=subprocess.run(command+list(args),cwd=tmp,env=cli_env,capture_output=True,text=True,timeout=120)
            if result.returncode:raise RuntimeError(f'CLI {args}: {result.stderr or result.stdout}')
            return json.loads(result.stdout)
        for cmd in ([],['help'],['generate','--help'],['resume','--help'],['verify','--help'],['audit','--help'],['inspect','--help'],['export-csv','--help'],['version','--help']):
            subprocess.run(command+(cmd or ['--help']),cwd=tmp,env=cli_env,check=True,capture_output=True,timeout=30)
        version=call('version')
        assert version['package_version']=='1.0.0rc1'
        common=['--config','example.json','--output-dir','runs']
        call('generate',*common,'--run-id','A','--dry-run')
        manifests={}
        for run in ('A','B','C'):
            if run=='B':
                call('generate',*common,'--run-id',run,'--stop-after-commits','1')
                manifests[run]=call('resume',*common,'--run-id',run)
            else:manifests[run]=call('generate',*common,'--run-id',run)
        reports={r:call('verify','--run-dir',f'runs/{r}') for r in manifests}
        call('inspect','--run-dir','runs/A')
        call('resume',*common,'--run-id','A')
        from xpookynet_slocc.release_specification import make_release
        spec=make_release(json.loads(config.read_text())['generation'])
        (tmp/'spec.json').write_text(json.dumps(spec))
        audit=call('audit','--run-dir',str(tmp/'runs/A'),'--spec','spec.json')
        shard=next((tmp/'runs/A').glob('exploratory/2q/*.parquet'))
        exported=call('export-csv','--shard',str(shard),'--output','small.csv','--max-rows','100')
        # run_id is execution provenance; compare scientific row contents unchanged.
        import pyarrow.parquet as pq
        def rows(run):
            result=[]
            for shard in (tmp/f'runs/{run}').glob('*/*q/*.parquet'):
                for row in pq.read_table(shard).to_pylist():
                    row.pop('run_id');result.append(row)
            return sorted(result,key=lambda x:x['sample_id'])
        a=rows('A');assert a==rows('B')==rows('C')
        rejection_logs=[(tmp/f'runs/{r}/diagnostics/rejected_attempts.jsonl').read_text() for r in ('A','B','C')]
        assert rejection_logs[0]==rejection_logs[1]==rejection_logs[2]
        assert all(r['status']=='PASS' for r in reports.values())
        classes=sorted({r['verified_slocc_class'] for r in a});assert len(classes)==8
        assert len({r['sample_id'] for r in a})==len(a)
        return {'python_blocks_executed':checked,'cli_backend':'installed executable' if cli else 'source module', 'cli_version':version['package_version'],'accepted_rows':len(a),'classes':classes,'fresh_resumed_fresh_scientific_rows_equal':True,'csv_export':exported,'audit_status':audit.get('quality',{}).get('status'),'verification':'PASS','rejection_diagnostics_equal':True,'audit_path_policy':'absolute path; existing RC relative-path audit defect documented'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--cli',help='Optional installed canonical executable');p.add_argument('--report',type=Path);args=p.parse_args()
    counts,failures=check_static()
    result={'static_checks':counts,'failures':failures,'mermaid_scope':'fences/declarations/delimiters only; not rendered','link_scope':'relative file targets; no external-link availability or anchor resolution claim'}
    if args.execute and not failures:result['execution']=execute(args.cli)
    result['status']='FAIL' if failures else 'PASS'
    if args.report:args.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));raise SystemExit(bool(failures))
