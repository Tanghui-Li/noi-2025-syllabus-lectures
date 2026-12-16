#!/usr/bin/env python3
"""Restore unchanged PDFs, compile changed lectures, and publish static files."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from generate_html import build_html

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
PUBLIC = BUILD / 'site'
PLAN = BUILD / 'plan.json'
BRANCH = 'gh-pages'
REF = 'refs/heads/' + BRANCH


def git(*args, env=None, check=True):
    return subprocess.run(['git', *args], cwd=ROOT, env=env, check=check,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def blob(revision, path):
    return git('show', f'{revision}:{path}')


def files_at(revision):
    return set(git('ls-tree', '-r', '--name-only', '-z', revision).decode().split('\0')) - {''}


def prepare():
    current = git('rev-parse', 'HEAD').decode().strip()
    # An absent branch is normal on the first run. Network errors must fail the job.
    remote = git('ls-remote', '--heads', 'origin', REF).decode().split()
    previous = remote[0] if remote else ''
    old_source, old_files = '', set()
    if previous:
        git('fetch', '--no-tags', 'origin', REF)
        old_files = files_at(previous)
        if '.source-commit' in old_files:
            old_source = blob(previous, '.source-commit').decode().strip()
    sources = sorted(p for p in files_at(current) if '/' not in p and p.endswith('.tex'))
    if not sources:
        raise RuntimeError('未找到讲稿源文件')
    old_source_ok = bool(old_source) and subprocess.run(
        ['git', 'cat-file', '-e', old_source+'^{commit}'], cwd=ROOT,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    changed = set()
    if old_source_ok:
        changed = set(git('diff', '--name-only', '--no-renames', '-z', old_source, current).decode().split('\0'))
    # Present lectures are standalone. If shared TeX resources are added or changed,
    # rebuild conservatively (an unchanged lecture may depend on them).
    shared = any(Path(p).suffix.lower() in {'.sty','.cls','.bib','.bst','.tikz','.png','.jpg','.jpeg','.svg','.eps','.otf','.ttf','.pdf'}
                 or (p.endswith('.tex') and '/' in p) for p in changed)
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    (PUBLIC/'pdf').mkdir(parents=True)
    todo = []
    for name in sources:
        target = 'pdf/' + Path(name).with_suffix('.pdf').name
        if not old_source_ok or shared or name in changed or target not in old_files:
            todo.append(name)
        else:
            (PUBLIC/target).write_bytes(blob(previous, target))
    PLAN.write_text(json.dumps(dict(source=current, previous=previous, sources=sources, todo=todo), ensure_ascii=False), encoding='utf-8')
    print(f'需要编译 {len(todo)} 份；沿用 {len(sources)-len(todo)} 份 PDF。', flush=True)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f'compile={str(bool(todo)).lower()}\n')


def compile_one(name):
    with tempfile.TemporaryDirectory(prefix='lecture-', dir=BUILD) as tmp:
        for _ in range(2):
            result = subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error','-file-line-error',
                                     '-output-directory='+tmp, name], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(name+'\n'+result.stdout.decode(errors='replace')[-10000:])
        pdf = Path(name).with_suffix('.pdf').name
        shutil.copy2(Path(tmp)/pdf, PUBLIC/'pdf'/pdf)
        print('已编译：'+name, flush=True)


def build():
    plan = json.loads(PLAN.read_text(encoding='utf-8'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(4, os.cpu_count() or 1))) as pool:
        list(pool.map(compile_one, plan['todo']))
    for name in plan['sources']:
        shutil.copy2(ROOT/name, PUBLIC/name)
    for name in ('index.html','README.md','CHANGELOG.md','CONTRIBUTING.md','CODE_OF_CONDUCT.md','.nojekyll'):
        shutil.copy2(ROOT/name, PUBLIC/name)
    build_html(ROOT, PUBLIC)
    (PUBLIC/'.source-commit').write_text(plan['source']+'\n')
    print('网站文件已准备完成。')


def store():
    # Only the generated branch is replaced, so it keeps a single current snapshot.
    # Never touch the main branch or add ignored PDFs to its index.
    plan = json.loads(PLAN.read_text(encoding='utf-8'))
    env = dict(os.environ, GIT_INDEX_FILE=str(BUILD/'publish.index'),
               GIT_AUTHOR_NAME='github-actions[bot]', GIT_AUTHOR_EMAIL='41898282+github-actions[bot]@users.noreply.github.com',
               GIT_COMMITTER_NAME='github-actions[bot]', GIT_COMMITTER_EMAIL='41898282+github-actions[bot]@users.noreply.github.com')
    Path(env['GIT_INDEX_FILE']).unlink(missing_ok=True)
    git('read-tree','--empty',env=env)
    git('--work-tree='+str(PUBLIC),'add','-f','--all',env=env)
    tree = git('write-tree',env=env).decode().strip()
    commit = git('commit-tree',tree,'-m','Publish '+plan['source'],env=env).decode().strip()
    git('push',f'--force-with-lease={REF}:{plan["previous"]}','origin',f'{commit}:{REF}',env=env)
    print('产物分支已更新。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('prepare','build','store'))
    stage = parser.parse_args().stage
    try:
        {'prepare':prepare,'build':build,'store':store}[stage]()
    except subprocess.CalledProcessError as e:
        raise SystemExit(e.stderr.decode(errors='replace')) from e
