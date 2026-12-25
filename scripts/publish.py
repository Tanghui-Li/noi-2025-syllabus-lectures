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
from layout import ROOT, TEX, SITE, lecture_manifest, changed_lectures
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


def blobs_at(revision):
    result = {}
    for record in git('ls-tree','-r','-z',revision).decode().split('\0'):
        if record:
            metadata, path = record.split('\t',1)
            mode, kind, sha = metadata.split()
            if kind == 'blob':
                result[path] = sha
    return result


def clean_source():
    if git('status','--porcelain','--untracked-files=normal').strip():
        raise RuntimeError('构建要求干净的 Git 工作区；请先提交源文件修改。')
    return git('rev-parse','HEAD').decode().strip()

def read_plan():
    plan=json.loads(PLAN.read_text(encoding='utf-8'))
    if clean_source()!=plan['source']:
        raise RuntimeError('源版本已变化，请重新执行 prepare。')
    return plan

def prepare():
    current = clean_source()
    # An absent branch is normal on the first run. Network errors must fail the job.
    remote = git('ls-remote', '--heads', 'origin', REF).decode().split()
    previous = remote[0] if remote else ''
    old_source, old_files = '', set()
    if previous:
        git('fetch', '--no-tags', 'origin', REF)
        old_files = files_at(previous)
        if '.source-commit' in old_files:
            old_source = blob(previous, '.source-commit').decode().strip()
    current_blobs = blobs_at(current)
    manifest = lecture_manifest(current_blobs)
    sources = sorted(path for path,_ in manifest.values())
    if not sources or any(Path(p).parent != TEX for p in sources):
        raise RuntimeError('讲稿必须位于 content/tex/')
    old_source_ok = bool(old_source) and subprocess.run(
        ['git', 'cat-file', '-e', old_source+'^{commit}'], cwd=ROOT,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    old_blobs = blobs_at(old_source) if old_source_ok else {}
    rebuild = set(changed_lectures(current_blobs, old_blobs, old_files))
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    (PUBLIC/'pdf').mkdir(parents=True)
    todo = []
    for name in sources:
        target = 'pdf/' + Path(name).with_suffix('.pdf').name
        if not old_source_ok or name in rebuild:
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
                                     '-output-directory='+tmp, Path(name).name], cwd=ROOT/Path(name).parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(name+'\n'+result.stdout.decode(errors='replace')[-10000:])
        pdf = Path(name).with_suffix('.pdf').name
        shutil.copy2(Path(tmp)/pdf, PUBLIC/'pdf'/pdf)
        print('已编译：'+name, flush=True)


def build():
    plan = read_plan()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(4, os.cpu_count() or 1))) as pool:
        list(pool.map(compile_one, plan['todo']))
    # Only generated PDFs/HTML, runtime assets and reader-facing documentation.
    # TeX and authoring sources belong exclusively to main.
    shutil.copy2(ROOT/SITE/'.nojekyll',PUBLIC/'.nojekyll')
    for name in ('README.md','CHANGELOG.md','CONTRIBUTING.md','CODE_OF_CONDUCT.md'):
        shutil.copy2(ROOT/name, PUBLIC/name)
    build_html(ROOT, PUBLIC)
    (PUBLIC/'.source-commit').write_text(plan['source']+'\n')
    print('网站文件已准备完成。')


def store():
    # Only the generated branch is replaced, so it keeps a single current snapshot.
    # Never touch the main branch or add ignored PDFs to its index.
    plan = read_plan()
    if (PUBLIC/'.source-commit').read_text(encoding='utf-8').strip()!=plan['source']:
        raise RuntimeError('发布目录与构建计划版本不一致')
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
