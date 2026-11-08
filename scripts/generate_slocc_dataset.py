#!/usr/bin/env python3
"""Generate a small configured dataset or resume a local POSIX run."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from xpookynet_slocc.dataset_pipeline import run_dataset


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    result=run_dataset(json.loads(args.config.read_text()),args.output_dir,args.run_id,resume=args.resume,dry_run=args.dry_run)
    print(json.dumps({k:result[k] for k in ('status','configuration_hash','committed_samples','rejected_attempts') if k in result},indent=2))

if __name__=='__main__': main()
