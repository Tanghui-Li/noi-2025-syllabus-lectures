#!/usr/bin/env python3
"""Validate authored web data before expensive compilation."""
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from layout import ROOT, SITE, MATH, DATA, TEX, SUPPLEMENTS, PROGRAMS, ASSETS, read_json
from web_terms import load_guided,load_review,load_glossary,annotate_article
from pdf_web import MATH_IDS,web_math_tex
from lesson_page import load_basics, load_template, basic_fragments, render_page
from catalogue import load_catalogue, render_index
from content_data import load_deeper, load_examples, load_supplement

entries=load_catalogue(ROOT)
ids={x['id'] for x in entries}
assert len(ids)==277
assert render_index(ROOT,entries,12345).count('12345 页')==1
guided=load_guided(ROOT,ids)
glossary=load_glossary(ROOT,ids)
assert set(guided)==ids
review=load_review(ROOT,ids)
assert not list((ROOT/DATA).glob('guided-*.json'))
assert not list((ROOT/DATA).glob('review-*.json'))
assert 'mask | (1<<1)' in guided['1.2.4.6']['paragraphs'][0]
assert 'H(X|Y)=0' in guided['3.4.9.1']['paragraphs'][0]
assert 'H(X|Y)=1' in guided['3.4.9.1']['paragraphs'][0]
assert 'D(P||Q)' in guided['3.4.9.1']['paragraphs'][1]
# The same term, including aliases, gets one explanation per page; existing
# source code, mathematics, references and links must not be rewritten.
fixture=('<article class="reading textbook"><p>线段树与树状数组、BIT。'
         '<code>BIT</code>，<math><mi>BIT</mi></math>，线段树。</p>'
         '<h2 class="chapter" id="chapter-2">参考资料</h2><p>拓扑排序</p></article>')
page,n=annotate_article(fixture,'1.4.4.1',glossary)
assert n==2
assert page.count('class="term-explanation"')==2
assert 'href="2.3.3.3.html"' in page and 'href="2.3.3.2.html"' in page
assert '<code>BIT</code>' in page and '<math><mi>BIT</mi></math>' in page
assert '<p>拓扑排序</p>' in page
own,n=annotate_article('<article class="reading textbook"><p>线段树，线段树。</p></article>','2.3.3.3',glossary)
assert n==1 and 'href="2.3.3.3.html"' not in own
print(f'{len(guided)} 讲导学数据、{len(glossary[0])} 个术语别名及术语渲染回归测试通过。')

assert {x.stem for x in (ROOT/MATH).glob('*.md')}==MATH_IDS
for ident in MATH_IDS:
    raw=(ROOT/MATH/f'{ident}.md').read_text(encoding='utf-8')
    assert len(raw)>2200 and len(re.findall(r'^## ',raw,re.M))>=7,ident
assert web_math_tex(r'\begin{pmatrix}1&\color{blue}2\\3&4\end{pmatrix}')==r'\begin{pmatrix}1&2\\3&4\end{pmatrix}'
assert web_math_tex(r'2S_{\rm signed}')==r'2S_{\mathrm{signed}}'

# The canonical source layout must not contain generated or legacy copies.
assert not (ROOT/'web').exists()
assert not list(ROOT.glob('*.tex'))
assert not (ROOT/'index.html').exists()
assert not (ROOT/SITE/'index.html').exists()
assert not list((ROOT/'content'/'html').rglob('*.html'))
basics=load_basics(ROOT,ids)
template=load_template(ROOT)
for entry in entries:
    ident=entry['id']
    parts=basic_fragments(ident,basics[ident])
    shell=render_page(template,entry,''.join(parts))
    assert shell.count(f'data-demo="{ident}"')==1,ident
    assert 'NOI 2025' not in shell,ident
    assert 'PDF 讲稿' in shell,ident
assert {p.stem for p in (ROOT/SUPPLEMENTS).glob('*.md')}==ids
assert {p.name.split('-',1)[0] for p in (ROOT/TEX).glob('*.tex')}==ids
assert len(list((ROOT/TEX).glob('*.tex')))==len(ids)
assert {p.name for p in (ROOT/ASSETS).iterdir()}=={'course.css','course.js','advanced.js','labs.js','math-labs.js'}

examples=load_examples(ROOT,ids)
deeper=load_deeper(ROOT,ids)
for ident in ids:
    load_supplement(ROOT,ident)
print(f'{len(ids)} 讲基础数据和例题、{len(deeper)} 个深入专题、{len(examples)} 份程序数据通过完整预检。')
