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
        self.exercise_count=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        classes=a.get('class','').split()
        if 'id' in a:
            self.ids.add(a['id'])
        if tag=='article' and 'textbook' in classes:
            self.articles+=1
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
        if tag=='details':
            self.exercise_count+=1
    def handle_data(self,data):
        if self.heading is not None:
            self.heading.append(data)
    def handle_endtag(self,tag):
        if tag=='nav':
            self.in_toc=False
        if tag=='h2' and self.heading is not None:
            self.h2.append(''.join(self.heading))
            self.heading=None

root=Path(sys.argv[1]).resolve()
report=json.loads((root/'web/build-report.json').read_text(encoding='utf-8'))
assert len(report)==277
assert all(x['integrated'] for x in report)
assert sum(x['extension'] for x in report)==28
assert sum(x['complete_program'] for x in report)==21
for item in report:
    path=root/'web/lessons'/f'{item["id"]}.html'
    p=Page()
    p.feed(path.read_text(encoding='utf-8'))
    assert p.articles==1 and p.demos==1,(path,p.articles,p.demos)
    assert {'practice','worked-example'}<=p.ids,path
    assert p.exercise_count>=2,path
    assert not {'原理','实例与推演','详细讲解'} & set(p.h2),path
    assert all(s.startswith('#') and unquote(s[1:]) in p.ids for s in p.toc),(path,p.toc)
    assert '#practice' in p.toc,path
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
print('277 讲的连续正文、目录锚点、练习与站内资源检查通过。')
