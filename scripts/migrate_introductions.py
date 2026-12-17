"""One-time lossless conversion of legacy per-course HTML into basic data."""
import html
import json
import re
import shutil
from layout import ROOT, DATA, SITE, HTML
from lesson_page import NAME, catalogue, load_template, basic_fragments, render_page

legacy=ROOT/HTML/'introductions'
target=ROOT/DATA/'basics.json'
if not legacy.exists():
    if not target.is_file():
        raise RuntimeError('No legacy HTML or migrated data')
    raise SystemExit(0)
if target.exists():
    raise RuntimeError('Refusing to overwrite existing basic data')

entries=catalogue((ROOT/SITE/'index.html').read_text(encoding='utf-8'))
template=load_template(ROOT)
pattern=(r'<section><h2>原理</h2>(.*?)</section>\s*'
         r'<section><h2>实例与推演</h2>(.*?)</section>\s*'
         r'<section><h2>随堂练习</h2>(.*?)</section>')
data={}
for entry in entries:
    ident=entry['id']
    old=(legacy/f'{ident}.html').read_text(encoding='utf-8').replace('NOI 2025',NAME).strip()
    match=re.search(pattern,old,re.S)
    if not match:
        raise RuntimeError(f'{ident}: missing original sections')
    principle,example,exercise=match.groups()
    marker=f'<div data-demo="{ident}"></div>'
    if not example.endswith(marker) or example.count(marker)!=1:
        raise RuntimeError(f'{ident}: invalid demo placement')
    ex=example[:-len(marker)]
    # Extract plain text only when the markup matches the original structure.
    paragraphs=[re.fullmatch(r'<p>([^<>]*)</p>',x,re.S) for x in (principle,ex)]
    practice=re.fullmatch(r'<p>([^<>]*)</p><details><summary>查看解析</summary><p>([^<>]*)</p></details>',exercise,re.S)
    if all(paragraphs) and practice:
        item=dict(zip(('principle','example','question','answer'),
                      map(html.unescape,[paragraphs[0][1],paragraphs[1][1],practice[1],practice[2]])))
    else:
        # Keep uncommon authored HTML exactly; the exercise is split before
        # the original answer details and reconstructed unchanged.
        split=exercise.find('<details')
        if split<=0:
            raise RuntimeError(f'{ident}: missing exercise answer')
        item={'principle':principle,'example':ex,'question':exercise[:split],
              'answer':exercise[split:],'rich_html':True}
    label=html.unescape(re.search(r'<div class="eyebrow">(.*?)</div>',old,re.S)[1])
    if label.startswith(entry['eyebrow']):
        suffix=label[len(entry['eyebrow']):]
        if suffix:item['eyebrow_suffix']=suffix
    else:
        item['eyebrow_override']=label
    # Confirm that reconstructed teaching blocks preserve exactly the same
    # decoded markup/text (escaping of literal quotes may differ).
    reconstructed=basic_fragments(ident,item)
    if tuple(map(html.unescape,reconstructed))!=tuple(map(html.unescape,match.groups())):
        raise RuntimeError(f'{ident}: basic text round trip mismatch')
    # Confirm the shared template preserves the rest of the original page,
    # including all headings, PDF links and navigation.
    shell=render_page(template,entry,item,match.group())
    shell=shell.replace('<main class="lesson-main">','<main>',1)
    for js in ('advanced','labs','math-labs'):
        shell=shell.replace(f'<script src="../{js}.js" defer></script>','',1)
    if html.unescape(shell)!=html.unescape(old):
        raise RuntimeError(f'{ident}: legacy page shell differs from catalogue/template')
    data[ident]=item

if {p.stem for p in legacy.glob('*.html')}!=set(data):
    raise RuntimeError('Unexpected legacy files')
if any(p.suffix!='.html' or not p.is_file() for p in legacy.iterdir()):
    raise RuntimeError('Unexpected non-HTML legacy source')
# No deletion occurs until all 277 round trips have passed.
target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
shutil.rmtree(legacy)
print(f'已无损迁移 {len(data)} 讲；富文本例外 {sum(x.get("rich_html",False) for x in data.values())} 讲。',flush=True)
