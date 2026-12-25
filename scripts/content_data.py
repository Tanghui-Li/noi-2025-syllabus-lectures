"""Validate authored data using the same parsers in builds and tests."""
import re
from layout import DATA, PROGRAMS, SUPPLEMENTS, read_json

def load_deeper(root,ids):
    data=read_json(root/DATA/'deeper.json')
    if not isinstance(data,dict) or not set(data)<=ids:
        raise RuntimeError('Invalid extended chapter identifiers')
    for ident,item in data.items():
        if not isinstance(item,dict) or set(item)!={'title','paragraphs'}:
            raise RuntimeError(f'{ident}: invalid extended chapter fields')
        if not isinstance(item['title'],str) or not item['title'].strip():
            raise RuntimeError(f'{ident}: empty extension title')
        ps=item['paragraphs']
        if not isinstance(ps,list) or len(ps)<3 or any(not isinstance(p,str) or not p.strip() for p in ps):
            raise RuntimeError(f'{ident}: invalid extended chapter paragraphs')
    return data

def load_examples(root,ids):
    data=read_json(root/PROGRAMS/'examples.json')
    if not isinstance(data,dict) or not set(data)<=ids or set(data)!={p.stem for p in (root/PROGRAMS).glob('*.cpp')}:
        raise RuntimeError('Program coverage mismatch')
    for ident,item in data.items():
        if not isinstance(item,dict) or set(item)!={'title','problem','output','tests'}:
            raise RuntimeError(f'{ident}: invalid example fields')
        if any(not isinstance(item[k],str) or not item[k].strip() for k in ('title','problem','output')):
            raise RuntimeError(f'{ident}: empty example description')
        if not isinstance(item['tests'],list) or not item['tests']:
            raise RuntimeError(f'{ident}: no test cases')
        for test in item['tests']:
            if not isinstance(test,dict) or set(test)!={'input','output'} or any(not isinstance(v,str) for v in test.values()):
                raise RuntimeError(f'{ident}: invalid test case')
    return data

def load_supplement(root,ident):
    path=root/SUPPLEMENTS/f'{ident}.md'
    raw=path.read_text(encoding='utf-8')
    pattern=r'\A### ([^\n]+)\n\n\*\*问题。\*\* ([^\n]+)\n\n\*\*解法与推导。\*\* ([^\n]+)\n\n### 自主练习\n\n([^\n]+)\n\n<details><summary>展开解析</summary><p>(.*?)</p></details>\s*\Z'
    m=re.fullmatch(pattern,raw,re.S)
    if not m:
        raise RuntimeError(f'{ident}: malformed supplemental lesson')
    title,question,answer,exercise,solution=m.groups()
    if min(len(question),len(answer),len(exercise),len(solution))<5 or len(answer)<60:
        raise RuntimeError(f'{ident}: insufficient supplemental explanation')
    return title,question,answer,exercise,solution,raw
