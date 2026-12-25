#!/usr/bin/env python3
"""Verify the complete static site's file manifest and every local HTML link."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from layout import ROOT, ASSETS, PROGRAMS, read_json
from catalogue import load_catalogue

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=Counter()
        self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:
            self.ids[a['id']]+=1
        if tag=='a' and 'name' in a and a['name']!=a.get('id'):
            self.ids[a['name']]+=1
        for attr in ('href','src','poster'):
            if attr in a and a[attr]:
                self.links.append(a[attr])

def inspect(root,path,link,pages,pdf_pages):
    u=urlsplit(link)
    if u.scheme or u.netloc:
        return None
    assert not u.path.startswith('/'),(path,link,'root-relative link')
    target=(path.parent/unquote(u.path)).resolve() if u.path else path
    assert target.is_relative_to(root),(path,link,'link leaves site')
    if target.is_dir():
        target=target/'index.html'
    assert target.is_file(),(path,link,'missing file')
    fragment=unquote(u.fragment)
    if fragment and target in pages:
        assert fragment in pages[target].ids,(path,link,'missing HTML anchor')
    if fragment.startswith('page=') and target in pdf_pages:
        n=fragment[5:]
        assert n.isdigit() and 1<=int(n)<=pdf_pages[target],(path,link,'invalid PDF page')
    return target

def main(root):
    entries=load_catalogue(ROOT)
    report=read_json(root/'web'/'build-report.json')
    by_id={x['id']:x for x in report}
    expected={'index.html','.nojekyll','.source-commit','README.md','CHANGELOG.md','CONTRIBUTING.md','CODE_OF_CONDUCT.md',
              'web/build-report.json','web/pdf-audit.json'}
    expected.update('web/'+p.name for p in (ROOT/ASSETS).iterdir() if p.is_file())
    expected.update('web/programs/'+p.name for p in (ROOT/PROGRAMS).glob('*.cpp'))
    expected.update('web/lessons/'+e['id']+'.html' for e in entries)
    expected.update(unquote(e['pdf']) for e in entries)
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    pages={}
    pdf_pages={}
    for rel in sorted(expected):
        path=root/rel
        assert path.is_file(),(rel,'missing expected file')
        if path.suffix=='.html':
            parser=Links()
            parser.feed(path.read_text(encoding='utf-8'))
            parser.close()
            duplicates=[k for k,n in parser.ids.items() if n>1]
            assert not duplicates,(rel,'duplicate HTML IDs',duplicates)
            pages[path]=parser
    for e in entries:
        path=root/unquote(e['pdf'])
        pdf_pages[path]=by_id[e['id']]['pdf_pages']
        with path.open('rb') as stream:
            assert stream.read(5)==b'%PDF-',(path,'invalid PDF header')
            stream.seek(max(0,path.stat().st_size-2048))
            assert b'%%EOF' in stream.read(),(path,'incomplete PDF')
    for source in (ROOT/ASSETS).iterdir():
        if source.is_file():
            assert (root/'web'/source.name).read_bytes()==source.read_bytes(),source
    for source in (ROOT/PROGRAMS).glob('*.cpp'):
        assert (root/'web/programs'/source.name).read_bytes()==source.read_bytes(),source
    count=0
    figures=set()
    for path,page in pages.items():
        for link in page.links:
            target=inspect(root,path,link,pages,pdf_pages)
            if target is not None:
                count+=1
                rel=target.relative_to(root).as_posix()
                if rel.startswith('web/figures/'):
                    figures.add(rel)
    expected.update(figures)
    assert actual==expected,('unexpected/missing files',sorted(actual-expected),sorted(expected-actual))
    if all(x['pdf_pages']==x['frames']+1 for x in report):
        assert len(figures)==sum(x['figures'] for x in report),(len(figures),'figure report mismatch')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert (root/'.source-commit').read_text(encoding='utf-8').strip()==commit
    print(f'{len(pages)} 个 HTML 页面、{len(pdf_pages)} 份 PDF、{len(figures)} 张插图、{count} 条本地引用、{len(actual)} 个发布文件全部通过校验。')

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
