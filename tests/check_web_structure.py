#!/usr/bin/env python3
"""Validate the assembled textbook, navigation and local lesson resources."""
import json
import re
import sys
import traceback
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from layout import ROOT, DATA, PROGRAMS
from lesson_page import load_basics, basic_fragments
from web_terms import load_guided, load_review
from pdf_web import MATH_IDS

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=set()
        self.links=[]
        self.toc=[]
        self.in_toc=False
        self.articles=0
        self.demos=0
        self.h2=[]
        self.heading=None
        self.heading_attrs={}
        self.in_textbook=False
        self.legacy_headings=[]
        self.exercise_count=0
        self.text=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        classes=a.get('class','').split()
        if 'id' in a:
            self.ids.add(a['id'])
        if tag=='article' and 'textbook' in classes:
            self.articles+=1
            self.in_textbook=True
        if 'data-demo' in a:
            self.demos+=1
        if tag=='nav' and 'article-toc' in classes:
            self.in_toc=True
        if tag=='a' and 'href' in a:
            if self.in_toc:
                self.toc.append(a['href'])
            self.links.append(a['href'])
        if tag in ('script','img') and 'src' in a:
            self.links.append(a['src'])
        if tag=='link' and 'href' in a:
            self.links.append(a['href'])
        if tag=='h2':
            self.heading=[]
            self.heading_attrs=a
        if tag=='details':
            self.exercise_count+=1
    def handle_data(self,data):
        self.text.append(data)
        if self.heading is not None:
            self.heading.append(data)
    def handle_endtag(self,tag):
        if tag=='nav':
            self.in_toc=False
        if tag=='article':
            self.in_textbook=False
        if tag=='h2' and self.heading is not None:
            title=''.join(self.heading).strip()
            self.h2.append(title)
            # A native chapter may legitimately be called 原理. Reject only
            # the obsolete standalone/template headings, not teaching content.
            is_native_chapter=(self.in_textbook
                and 'chapter' in self.heading_attrs.get('class','').split()
                and re.fullmatch(r'chapter-\d+',self.heading_attrs.get('id','')) is not None)
            if title in {'原理','实例与推演','详细讲解'} and not is_native_chapter:
                self.legacy_headings.append(title)
            self.heading=None


def self_test():
    good=Page()
    good.feed('<article class="reading textbook"><section class="lesson-chapter">'
              '<h2 class="chapter" id="chapter-2">原理</h2><p>区间求和与整块标记</p>'
              '</section></article>')
    assert good.h2==['原理'] and not good.legacy_headings
    for title in ('原理','实例与推演','详细讲解'):
        for fixture in (
            f'<section><h2>{title}</h2></section>',
            f'<article class="reading textbook"><h2>{title}</h2></article>',
            f'<h2 class="chapter" id="chapter-2">{title}</h2>',
        ):
            bad=Page()
            bad.feed(fixture)
            assert bad.legacy_headings==[title],fixture
    print('章节回归测试通过：合法原理章节保留，旧模板板块仍被拒绝。')

def validate_page(root,item,guided,review,basics):
    path=root/'web/lessons'/f'{item["id"]}.html'
    p=Page()
    source=path.read_text(encoding='utf-8')
    p.feed(source)
    assert source.count('class="term-explanation"')==item['term_count'],(path,'term explanations',source.count('class="term-explanation"'),item['term_count'])
    assert p.articles==1 and p.demos==1,(path,p.articles,p.demos)
    anchors=re.findall(r'data-pdf-frame="(\d+)"',source)
    assert len(anchors)==len(set(anchors))==item['frames']==item['pdf_frame_anchors'],(path,'PDF frame count',len(anchors),len(set(anchors)),item['frames'],item['pdf_frame_anchors'])
    assert all(f'pdf-frame-{n}' in p.ids for n in anchors),path
    if item['id'] in MATH_IDS:
        assert item['math_chapters']>=7,path
        for n in range(1,item['math_chapters']+1):
            assert f'math-{n}' in p.ids and f'#math-{n}' in p.toc,(path,'math anchor',n,p.toc)
    else:
        assert item['math_chapters']==0,path
    assert 'NOIPDFFRAMETOKEN' not in source,path
    assert {'practice','worked-example'}<=p.ids,path
    assert p.exercise_count>=2,path
    assert not p.legacy_headings,(path,p.legacy_headings)
    assert all(s.startswith('#') and unquote(s[1:]) in p.ids for s in p.toc),(path,p.toc)
    assert '#practice' in p.toc,path
    assert item.get('guided')==1,path
    assert {'guided-intro','guided-example','guided-practice'}<=p.ids,path
    assert p.exercise_count>=4,path
    # HTMLParser decodes character references and joins text split by glossary
    # links. These checks ensure the authored content itself survived rendering.
    visible=''.join(p.text)
    basic=basics[item['id']]
    if not basic.get('rich_html'):
        for field in ('principle','example','question','answer'):
            assert basic[field] in visible,(path,'basic text not preserved',field)
    authored=guided[item['id']]
    for value in [authored['lead'],*authored['paragraphs'],authored['question'],authored['hint'],authored['answer']]:
        assert value in visible,(path,'guided text not preserved',value[:45])
    if item['review']:
        assert item['id'] in review,path
        assert {'review-example','review-practice'}<=p.ids,path
        assert p.exercise_count>=5,path
        for value in review[item['id']].values():
            assert value in visible,(path,'review text not preserved',value[:45])
    else:
        assert item['id'] not in review,path
    if item['extension']:
        assert 'extension' in p.ids,path
    if item['complete_program']:
        assert 'complete-program' in p.ids,path
    # Check the assets and cross-lesson links under the repository's control.
    # External reference links are intentionally excluded.
    for link in p.links:
        u=urlsplit(link)
        if u.scheme or u.netloc or not u.path:
            continue
        target=(path.parent/unquote(u.path)).resolve()
        if target.is_relative_to(root) and (target.suffix in {'.html','.pdf','.js','.css','.cpp'} or '/figures/' in str(target)):
            assert target.is_file(),(path,link)

def main(root):
    report=json.loads((root/'web/build-report.json').read_text(encoding='utf-8'))
    assert len(report)==277
    audits=json.loads((root/'web/pdf-audit.json').read_text(encoding='utf-8'))
    assert len(audits)==277 and {x['id'] for x in audits}=={x['id'] for x in report}
    assert all(x['pdf_pages']>0 and 'uncompared_pages' in x for x in audits)
    assert all(len(x['uncompared_pages'])==len(set(x['uncompared_pages'])) for x in audits)
    assert sum(x['math_chapters']>0 for x in report)==4
    assert len({x['id'] for x in report})==277
    index=(root/'index.html').read_text(encoding='utf-8')
    rows=re.findall(r'<article class="lecture".*?</article>',index,re.S)
    assert len(rows)==277
    for row in rows:
        ident=re.search(r'<span class="number">([^<]+)</span>',row).group(1)
        title=re.search(r'<a class="lecture-title" href="([^"]+)">(.+?)</a>',row,re.S)
        pdf=re.findall(r'<a href="(pdf/[^"]+)"[^>]*>PDF</a>',row)
        assert title and title.group(1)==f'web/lessons/{ident}.html' and len(pdf)==1,ident
        assert len(re.findall(r'<a\b',row))==2,ident
        assert (root/title.group(1)).is_file() and (root/unquote(pdf[0])).is_file(),ident
    assert all(x['integrated'] for x in report)
    deeper=json.loads((ROOT/DATA/'deeper.json').read_text(encoding='utf-8'))
    programs=json.loads((ROOT/PROGRAMS/'examples.json').read_text(encoding='utf-8'))
    assert {x['id'] for x in report if x['extension']}==set(deeper)
    assert {x['id'] for x in report if x['complete_program']}==set(programs)
    assert sum(x.get('guided',0) for x in report)==277
    ids={x['id'] for x in report}
    source_root=ROOT
    guided=load_guided(source_root,ids)
    review=load_review(source_root,ids)
    basics=load_basics(source_root,ids)
    assert {x['id'] for x in report if x['review']}==set(review)
    assert not (root/'web'/'guided.json').exists()
    assert not (root/'web'/'review.json').exists()
    assert not (root/'web'/'supplements').exists()
    assert not (root/'web'/'math').exists()
    assert not list(root.glob('*.tex'))
    assert not (root/'content').exists()
    assert not (root/'scripts').exists()
    assert not (root/'tests').exists()
    assert not (root/'site').exists()
    assert not (root/'web'/'programs'/'examples.json').exists()
    assert not (root/'web'/'deeper.json').exists()
    assert not (root/'web'/'glossary.json').exists()
    failures=[]
    for item in report:
        try:
            validate_page(root,item,guided,review,basics)
        except (AssertionError, OSError, ValueError) as exc:
            failures.append(f'{item["id"]}: {traceback.format_exc()}')
    if failures:
        print('\n'.join(failures),file=sys.stderr)
        raise SystemExit(f'{len(failures)} / {len(report)} 讲未通过校验')
    print('277 讲的连续正文、目录锚点、练习与站内资源检查通过。')

if __name__=='__main__':
    self_test()
    if sys.argv[1:]!=['--self-test']:
        main(Path(sys.argv[1]).resolve())
