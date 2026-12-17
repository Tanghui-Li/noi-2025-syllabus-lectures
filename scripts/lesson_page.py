"""Course catalogue, shared lesson template and authored introductory material."""
import html
import json
import re
from string import Template
from urllib.parse import unquote
from layout import DATA, SITE

NAME = 'NOI大纲（2025版）'
LEVELS = {'1':'入门级', '2':'提高级', '3':'NOI 级'}
FIELDS = {'principle','example','question','answer'}

def catalogue(index):
    entries=[]
    for row in re.findall(r'<article class="lecture".*?</article>',index,re.S):
        ident=re.search(r'<span class="number">([^<]+)</span>',row).group(1)
        title=re.search(r'<a class="lecture-title" href="([^"]+)">(.*?)</a>',row,re.S)
        pdf=re.findall(r'<a href="([^"]+)"[^>]*>PDF</a>',row)
        level=re.search(r'data-level="([^"]+)"',row).group(1)
        difficulty=re.search(r'data-difficulty="([^"]+)"',row).group(1)
        if title is None or len(pdf)!=1 or len(re.findall(r'<a\b',row))!=2:
            raise RuntimeError(f'{ident}: invalid catalogue entry')
        if title.group(1)!=f'web/lessons/{ident}.html' or not pdf[0].startswith('pdf/'):
            raise RuntimeError(f'{ident}: invalid catalogue link')
        entries.append(dict(id=ident, title=html.unescape(title.group(2)), pdf=pdf[0],
                            stem=unquote(pdf[0][4:]).removesuffix('.pdf'),
                            eyebrow=f'{LEVELS[level]} · {ident} · 难度 {difficulty}'))
    if len(entries)!=277 or len({x['id'] for x in entries})!=277:
        raise RuntimeError('Catalogue must contain 277 distinct courses')
    for i,item in enumerate(entries):
        item['navigation']=(f'<a href="{entries[i-1]["id"]}.html">← 上一讲</a>' if i else '<span></span>')
        if i+1<len(entries):
            item['navigation']+=f'<a href="{entries[i+1]["id"]}.html">下一讲 →</a>'
    return entries

def load_basics(root,ids):
    data=json.loads((root/DATA/'basics.json').read_text(encoding='utf-8'))
    if set(data)!=ids:
        raise RuntimeError(f'Basic content coverage mismatch: {set(data)^ids}')
    for ident,item in data.items():
        if set(item)-FIELDS-{'eyebrow_suffix','eyebrow_override','rich_html'} or not FIELDS<=set(item):
            raise RuntimeError(f'{ident}: invalid basic content fields')
        if any(not isinstance(item[k],str) or not item[k].strip() for k in FIELDS):
            raise RuntimeError(f'{ident}: empty basic content')
        if 'rich_html' in item and item['rich_html'] is not True:
            raise RuntimeError(f'{ident}: invalid rich_html marker')
        for k in ('eyebrow_suffix','eyebrow_override'):
            if k in item and (not isinstance(item[k],str) or not item[k]):
                raise RuntimeError(f'{ident}: invalid eyebrow')
    return data

def basic_fragments(ident,item):
    # Most entries are plain text; preserve exceptional authored inline markup.
    if item.get('rich_html'):
        return item['principle'],item['example']+f'<div data-demo="{ident}"></div>',item['question']+item['answer']
    p=lambda s:'<p>'+html.escape(s,quote=True)+'</p>'
    return (p(item['principle']),p(item['example'])+f'<div data-demo="{ident}"></div>',
            p(item['question'])+'<details><summary>查看解析</summary>'+p(item['answer'])+'</details>')

def load_template(root):
    return Template((root/SITE/'templates'/'lesson.html').read_text(encoding='utf-8').strip())

def render_page(template,entry,basic,article):
    eyebrow=basic.get('eyebrow_override',entry['eyebrow']+basic.get('eyebrow_suffix',''))
    return template.substitute(name=NAME,title=html.escape(entry['title'],quote=True),
                               pdf=html.escape(entry['pdf'],quote=True),
                               eyebrow=html.escape(eyebrow,quote=True),
                               navigation=entry['navigation'],article=article)
