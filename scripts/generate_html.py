#!/usr/bin/env python3
"""Publish independently authored web lessons and validate catalogue coverage."""
import re
import shutil
from pathlib import Path

def build_html(root, public):
    root, public = Path(root), Path(public)
    index_path = public / 'index.html'
    index = index_path.read_text(encoding='utf-8')
    source = root / 'web'
    ids = set(re.findall(r'<span class="number">([^<]+)</span>', index))
    actual = {p.stem for p in (source/'lessons').glob('*.html')}
    if ids != actual or len(ids) != 277:
        raise RuntimeError(f'HTML coverage mismatch: missing={ids-actual}, extra={actual-ids}')
    for ident in ids:
        content = (source/'lessons'/f'{ident}.html').read_text(encoding='utf-8')
        if not all(s in content for s in ('<h1>', '<h2>原理</h2>', '<h2>实例与推演</h2>', '<h2>随堂练习</h2>', '<details>')):
            raise RuntimeError(f'Incomplete lesson: {ident}')
    shutil.copytree(source, public/'web', dirs_exist_ok=True)
    def link(m):
        row = m.group(0)
        ident = re.search(r'<span class="number">([^<]+)</span>',row).group(1)
        target = f'web/lessons/{ident}.html'
        row = re.sub(r'<a class="lecture-title" href="[^"]+"[^>]*>',f'<a class="lecture-title" href="{target}">',row,count=1)
        return row.replace('<div class="links">',f'<div class="links"><a href="{target}">HTML 课程</a>',1)
    index, n = re.subn(r'<article class="lecture".*?</article>',link,index,flags=re.S)
    if n != len(ids):
        raise RuntimeError('Catalogue row count mismatch')
    index = index.replace('提供 PDF 与 Beamer TeX 源文件。','提供独立 HTML 课程、PDF 与 Beamer TeX 源文件。')
    index = index.replace('.links{display:flex;gap:14px;', '.links{display:flex;flex-wrap:wrap;gap:10px;')
    index_path.write_text(index, encoding='utf-8')
    print(f'已发布 {n} 份独立 HTML 课程。', flush=True)
