"""Canonical catalogue and its static HTML rendering.

Course metadata is maintained once in site/catalogue.json. Both the homepage
and lesson pages are rendered from the same ordered records.
"""
import html
from itertools import groupby
import re
from urllib.parse import quote
from layout import SITE, TEX, read_json

LEVELS = {1:'入门级', 2:'提高级', 3:'NOI 级'}
LEVEL_COUNTS = {1:116, 2:94, 3:67}
FIELDS = {'id','title','level','difficulty','category','group','stem'}

def load_catalogue(root):
    raw=read_json(root/SITE/'catalogue.json')
    if not isinstance(raw,list):
        raise RuntimeError('catalogue must be an ordered list')
    entries=[]
    ids=set()
    stems=set()
    counts={level:0 for level in LEVELS}
    previous=None
    for item in raw:
        if not isinstance(item,dict) or not FIELDS<=set(item) or set(item)-FIELDS-{'eyebrow_suffix'}:
            raise RuntimeError(f'invalid catalogue record: {item!r}')
        ident=item['id']
        level=item['level']
        difficulty=item['difficulty']
        if (not isinstance(ident,str) or not re.fullmatch(r'[123](?:\.[1-9]\d*){2,3}',ident)
                or ident in ids or type(level) is not int or level not in LEVELS
                or int(ident[0])!=level or type(difficulty) is not int or not 1<=difficulty<=10):
            raise RuntimeError(f'invalid course ID/level/difficulty: {item!r}')
        for key in ('title','category','stem'):
            if not isinstance(item[key],str) or not item[key].strip():
                raise RuntimeError(f'{ident}: invalid {key}')
        if not isinstance(item['group'],str):
            raise RuntimeError(f'{ident}: invalid group')
        if 'eyebrow_suffix' in item and (not isinstance(item['eyebrow_suffix'],str) or not item['eyebrow_suffix']):
            raise RuntimeError(f'{ident}: invalid eyebrow suffix')
        stem=item['stem']
        if not stem.startswith(ident+'-') or '/' in stem or '\\' in stem or stem in stems:
            raise RuntimeError(f'{ident}: invalid or repeated source filename')
        order=tuple(map(int,ident.split('.')))
        if previous is not None and order<=previous:
            raise RuntimeError(f'{ident}: catalogue out of order')
        previous=order
        ids.add(ident)
        stems.add(stem)
        counts[level]+=1
        entries.append(dict(item,pdf='pdf/'+quote(stem+'.pdf',safe=''),
                            eyebrow=f'{LEVELS[level]} · {ident} · 难度 {difficulty}'+item.get('eyebrow_suffix','')))
    if counts!=LEVEL_COUNTS:
        raise RuntimeError(f'catalogue level coverage mismatch: {counts}')
    actual={p.stem for p in (root/TEX).glob('*.tex')}
    if actual!=stems:
        raise RuntimeError(f'catalogue/TeX mismatch: missing {stems-actual}; extra {actual-stems}')
    for i,item in enumerate(entries):
        item['navigation']=(f'<a href="{entries[i-1]["id"]}.html">← 上一讲</a>' if i else '<span></span>')
        if i+1<len(entries):
            item['navigation']+=f'<a href="{entries[i+1]["id"]}.html">下一讲 →</a>'
    return entries

def render_row(item):
    e=lambda s:html.escape(s,quote=True)
    ident,title,level,difficulty=(item[k] for k in ('id','title','level','difficulty'))
    search=e(' '.join((ident,title,item['category'],item['group'])))
    return (f'<article class="lecture" data-level="{level}" data-difficulty="{difficulty}" data-search="{search}">'
            f'<span class="number">{ident}</span><a class="lecture-title" href="web/lessons/{ident}.html">{e(title)}</a>'
            f'<span class="meta">难度 {difficulty}</span><div class="links">'
            f'<a href="{e(item["pdf"])}" target="_blank" rel="noopener">PDF</a></div></article>')

def render_index(root,entries,pdf_pages):
    chunks=[]
    for level,items in groupby(entries,key=lambda x:x['level']):
        items=list(items)
        chunks.append(f'<section class="level" id="level-{level}" data-level="{level}"><h2>{LEVELS[level]} <small>{len(items)} 份讲稿</small></h2>')
        for category,rows in groupby(items,key=lambda x:x['category']):
            chunks.append(f'<section class="category"><h3>{html.escape(category)}</h3><div class="rows">')
            for group,group_rows in groupby(rows,key=lambda x:x['group']):
                if group:
                    chunks.append(f'<h4 class="group">{html.escape(group)}</h4>')
                chunks.extend(render_row(x) for x in group_rows)
            chunks.append('</div></section>')
        chunks.append('</section>')
    text=(root/SITE/'templates'/'index.html').read_text(encoding='utf-8')
    replacements={'CATALOGUE':''.join(chunks),'TOTAL':str(len(entries)),'PDF_PAGES':str(pdf_pages)}
    for level in LEVELS:
        replacements[f'LEVEL{level}']=str(sum(x['level']==level for x in entries))
    for k,v in replacements.items():
        token='@@'+k+'@@'
        if token not in text:
            raise RuntimeError(f'index template missing {token}')
        text=text.replace(token,v)
    if re.search(r'@@[A-Z0-9_]+@@',text):
        raise RuntimeError('unresolved index template token')
    return text
