#!/usr/bin/env python3
"""Compile the complete teaching examples and verify every declared sample."""
import concurrent.futures
import subprocess
import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from layout import ROOT, PROGRAMS as PROGRAM_PATH
from catalogue import load_catalogue
from content_data import load_examples
from web_program_oracles import cases, matches, ROUNDS

PROGRAMS=ROOT/PROGRAM_PATH

def verify_one(item):
    ident,example=item
    with tempfile.TemporaryDirectory(prefix='noi-example-') as tmp:
        exe=Path(tmp)/'main'
        src=PROGRAMS/f'{ident}.cpp'
        subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra',str(src),'-o',str(exe)],check=True,timeout=60)
        for i,test in enumerate(example['tests'],1):
            result=subprocess.run([str(exe)],input=test['input'],text=True,capture_output=True,check=True,timeout=5)
            if result.stdout!=test['output']:
                raise RuntimeError(f'{ident} sample {i}: expected {test["output"]!r}; got {result.stdout!r}')
        for i,(inp,expected) in enumerate(cases(ident),1):
            result=subprocess.run([str(exe)],input=inp,text=True,capture_output=True,check=True,timeout=5)
            if not matches(expected,result.stdout):
                raise RuntimeError(f'{ident} differential case {i}: input={inp!r}; expected={expected!r}; got={result.stdout!r}')
        print(f'{ident}: {len(example["tests"])} 样例、{ROUNDS} 组独立对拍通过',flush=True)
    return len(example['tests'])

if __name__=='__main__':
    examples=load_examples(ROOT,{x['id'] for x in load_catalogue(ROOT)})
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        n=sum(pool.map(verify_one,examples.items()))
    print(f'{len(examples)} 份完整程序、{n} 组样例和 {len(examples)*ROUNDS} 组独立对拍全部通过。')
