#!/usr/bin/env python3
"""Validate the assembled textbook, navigation and local lesson resources."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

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

def validate_page(root,item):
    path=root/'web/lessons'/f'{item["id"]}.html'
    p=Page()
    source=path.read_text(encoding='utf-8')
    p.feed(source)
    assert source.count('class="term-explanation"')==item['term_count'],path
    assert p.articles==1 and p.demos==1,(path,p.articles,p.demos)
    assert {'practice','worked-example'}<=p.ids,path
    assert p.exercise_count>=2,path
    assert not p.legacy_headings,(path,p.legacy_headings)
    assert all(s.startswith('#') and unquote(s[1:]) in p.ids for s in p.toc),(path,p.toc)
    assert '#practice' in p.toc,path
    if item.get('guided'):
        assert {'guided-intro','guided-example','guided-practice'}<=p.ids,path
        assert p.exercise_count>=4,path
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
    assert all(x['integrated'] for x in report)
    assert sum(x['extension'] for x in report)==28
    assert sum(x['complete_program'] for x in report)==21
    assert sum(x.get('guided',0) for x in report)==134
    failures=[]
    for item in report:
        try:
            validate_page(root,item)
        except (AssertionError, OSError, ValueError) as exc:
            failures.append(f'{item["id"]}: {exc}')
    if failures:
        print('\n'.join(failures),file=sys.stderr)
        raise SystemExit(f'{len(failures)} / {len(report)} 讲未通过校验')
    print('277 讲的连续正文、目录锚点、练习与站内资源检查通过。')

if __name__=='__main__':
    self_test()
    if sys.argv[1:]!=['--self-test']:
        main(Path(sys.argv[1]).resolve())
