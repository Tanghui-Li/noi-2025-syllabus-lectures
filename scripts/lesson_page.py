"""Course catalogue, shared lesson template and authored introductory material."""
import html
from string import Template
from layout import DATA, SITE, read_json

NAME = 'NOI大纲（2025版）'
FIELDS = {'principle','example','question','answer'}

def load_basics(root,ids):
    data=read_json(root/DATA/'basics.json')
    if set(data)!=ids:
        raise RuntimeError(f'Basic content coverage mismatch: {set(data)^ids}')
    for ident,item in data.items():
        if not isinstance(item,dict) or set(item)!=FIELDS:
            raise RuntimeError(f'{ident}: invalid basic content fields')
        if any(not isinstance(item[k],str) or not item[k].strip() for k in FIELDS):
            raise RuntimeError(f'{ident}: empty basic content')
    return data

def basic_fragments(ident,item):
    p=lambda s:'<p>'+html.escape(s,quote=True)+'</p>'
    return (p(item['principle']),p(item['example'])+f'<div data-demo="{ident}"></div>',
            p(item['question'])+'<details><summary>查看解析</summary>'+p(item['answer'])+'</details>')

def load_template(root):
    return Template((root/SITE/'templates'/'lesson.html').read_text(encoding='utf-8').strip())

def render_page(template,entry,article):
    eyebrow=entry['eyebrow']
    return template.substitute(name=NAME,title=html.escape(entry['title'],quote=True),
                               pdf=html.escape(entry['pdf'],quote=True),
                               eyebrow=html.escape(eyebrow,quote=True),
                               navigation=entry['navigation'],article=article)
