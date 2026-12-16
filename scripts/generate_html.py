#!/usr/bin/env python3
"""Build detailed, native HTML course pages from curated web introductions and the lecture corpus."""
import concurrent.futures
import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote

NAME = 'NOI大纲（2025版）'

def escape(s):
    return html.escape(s, quote=True)

def argument(s, i, left='{', right='}'):
    if i >= len(s) or s[i] != left:
        return None, i
    start = i+1
    depth = 1
    i += 1
    while i < len(s):
        if s[i] == '\\':
            i += 2
            continue
        if s[i] == left:
            depth += 1
        elif s[i] == right:
            depth -= 1
            if not depth:
                return s[start:i], i+1
        i += 1
    raise ValueError('Unbalanced TeX argument')

def spaces(s,i):
    while i<len(s) and s[i].isspace():
        i+=1
    return i

def extract(source):
    body = source.split(r'\begin{document}',1)[1].rsplit(r'\end{document}',1)[0]
    pattern = re.compile(r'\\section\*?\s*\{|\\begin\s*\{frame\}')
    pos, section, frames = 0, '基础', []
    while (m := pattern.search(body,pos)):
        if m.group().startswith(r'\section'):
            section,pos=argument(body,m.end()-1)
            continue
        start=m.end()
        end=re.search(r'\\end\s*\{frame\}',body[start:])
        if end is None:
            raise ValueError('Unclosed frame')
        raw=body[start:start+end.start()]
        pos=start+end.end()
        i=spaces(raw,0)
        for op,cl in (('<','>'),('[',']'),('<','>')):
            if i<len(raw) and raw[i]==op:
                _,i=argument(raw,i,op,cl)
                i=spaces(raw,i)
        title,j=argument(raw,i)
        if title is not None:
            raw=raw[j:]
        else:
            raw=raw[i:]
            ft=re.match(r'\\frametitle\s*\{',raw)
            if ft:
                title,j=argument(raw,ft.end()-1)
                raw=raw[j:]
        if re.fullmatch(r'\s*\\titlepage\s*',raw):
            frames.append((section,'',raw,True))
        else:
            frames.append((section,title or '补充说明',raw,False))
    if not frames:
        raise ValueError('No frames')
    return frames

def clean_title(s):
    return re.sub(r'\\(?:texttt|textbf|emph|textit)\{([^{}]*)\}',r'\1',s).replace(r'\_','_').replace(r'\&','&')

def render(root,public,entry):
    ident,stem=entry
    tex=(root/(stem+'.tex')).read_text(encoding='utf-8')
    frames=extract(tex)
    path=public/'web'/'lessons'/f'{ident}.html'
    intro=path.read_text(encoding='utf-8').replace('NOI 2025',NAME)
    parts=[]
    snippets={}
    chapter=None
    graphical=[]
    # Use actual text and code, not PDF images as the reading surface.
    # Code is extracted before LaTeX conversion to preserve every source character.
    for page,(section,title,body,cover) in enumerate(frames,1):
        if cover:
            continue
        if section!=chapter:
            chapter=section
            parts.append(r'\section{'+section+'}')
        parts.append(r'\subsection{'+title+'}')
        def code(m):
            key='NOICODETOKEN'+str(len(snippets))+'END'
            opts=m.group(2) or ''
            language='bash' if 'bash' in opts else ('cpp' if 'cpp' in opts else '')
            snippets[key]=f'<div class="code-box"><pre><code class="{language}">{escape(m.group(3).strip(chr(10)))}</code></pre></div>'
            return '\n\n'+key+'\n\n'
        body=re.sub(r'\\begin\{(lstlisting|verbatim)\}(\[[^\n]*?\])?\s*?\n(.*?)\\end\{\1\}',code,body,flags=re.S)
        # Only graphic environments are removed from text; their source is kept in a
        # separate SVG/PNG illustration where the original page mapping is exact.
        if re.search(r'\\begin\{(?:tikzpicture|pgfpicture|picture)\}|\\includegraphics',body):
            graphical.append((page,title))
            body=re.sub(r'\\begin\{(tikzpicture|pgfpicture|picture)\}.*?\\end\{\1\}','',body,flags=re.S)
            body=re.sub(r'\\includegraphics(?:\[[^\]]*\])?\{[^{}]*\}','',body)
            body+='\n\nNOIGRAPHICTOKEN'+str(page)+'END\n\n'
        body=re.sub(r'\\(?:pause|centering|raggedright|raggedleft)\b','',body)
        body=re.sub(r'\\(?:small|footnotesize|scriptsize|tiny|normalsize|large|Large|LARGE|huge|Huge)\b','',body)
        parts.append(body)
    result=subprocess.run(['pandoc','-f','latex','-t','html5','--mathml','--wrap=none'],input='\n\n'.join(parts),text=True,encoding='utf-8',capture_output=True,check=True)
    content=result.stdout
    for key,fragment in snippets.items():
        content=content.replace('<p>'+key+'</p>',fragment)
        if key in content:
            content=content.replace(key,fragment)
        if fragment not in content:
            raise RuntimeError(f'{ident}: lost code block {key}')
    if graphical:
        pdf=public/'pdf'/(stem+'.pdf')
        info=subprocess.run(['pdfinfo',str(pdf)],text=True,capture_output=True,check=True).stdout
        page_count=int(re.search(r'^Pages:\s+(\d+)',info,re.M).group(1))
        for page,title in graphical:
            token='NOIGRAPHICTOKEN'+str(page)+'END'
            if page_count==len(frames):
                assets=public/'web'/'figures'
                assets.mkdir(parents=True,exist_ok=True)
                fname=f'{ident}-{page:03d}.png'
                base=assets/fname.removesuffix('.png')
                subprocess.run(['pdftocairo','-png','-singlefile','-r','144','-f',str(page),'-l',str(page),str(pdf),str(base)],check=True,capture_output=True)
                fragment=f'<figure class="lecture-figure"><img src="../figures/{fname}" alt="{escape(clean_title(title))}" loading="lazy"><figcaption>原讲稿中的图示</figcaption></figure>'
            else:
                fragment='<p class="figure-note">相关图示可在本讲 PDF 中查看。</p>'
            content=content.replace('<p>'+token+'</p>',fragment).replace(token,fragment)
    # Promote chapter headings into a linked article outline. Subsections are
    # deliberately smaller than chapter headings and remain in the flow.
    toc=[]
    count=0
    def heading(m):
        nonlocal count
        count+=1
        label=m.group(2)
        target='chapter-'+str(count)
        toc.append(f'<a href="#{target}">{label}</a>')
        return f'<h2 class="chapter" id="{target}">{label}</h2>'
    content=re.sub(r'<h1([^>]*)>(.*?)</h1>',heading,content,flags=re.S)
    content=re.sub(r'<h2(?! class="chapter")([^>]*)>(.*?)</h2>',r'<h3\1>\2</h3>',content,flags=re.S)
    content=re.sub(r'<table(.*?)</table>',r'<div class="table-scroll"><table\1</table></div>',content,flags=re.S)
    if len(re.sub(r'<[^>]*>','',content).strip())<180 or count<1:
        raise RuntimeError(f'{ident}: unexpectedly short lecture content')
    # Keep the independent example, interactive experiments and solved exercise;
    # place the detailed explanatory material before the exercise.
    insert='<section class="deep"><h2>详细讲解</h2><nav class="chapter-index" aria-label="本讲章节">'+''.join(toc)+'</nav><div class="reading">'+content+'</div></section>'
    marker='<section><h2>随堂练习</h2>'
    if marker not in intro:
        raise RuntimeError(f'{ident}: no exercise section')
    intro=intro.replace(marker,insert+marker,1)
    intro=intro.replace('</head>','<script src="../advanced.js" defer></script></head>',1)
    path.write_text(intro,encoding='utf-8')
    return {'id':ident,'chapters':count,'frames':sum(not f[3] for f in frames),'code_blocks':len(snippets),'math_elements':content.count('<math '),'figures':len(graphical),'html_bytes':len(intro.encode()),'pandoc_warnings':result.stderr.strip()}

def build_html(root,public):
    root,public=Path(root),Path(public)
    index=(public/'index.html').read_text(encoding='utf-8')
    entries=[]
    for row in re.findall(r'<article class="lecture".*?</article>',index,re.S):
        ident=re.search(r'<span class="number">([^<]+)</span>',row).group(1)
        links=re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>',row)
        if len(links)!=2 or [x[1] for x in links]!=['HTML','PDF']:
            raise RuntimeError(f'{ident}: catalogue must contain exactly HTML and PDF')
        if links[0][0]!=f'web/lessons/{ident}.html' or not links[1][0].startswith('pdf/'):
            raise RuntimeError(f'{ident}: unexpected catalogue link')
        entries.append((ident,unquote(links[1][0][4:]).removesuffix('.pdf')))
    ids={e[0] for e in entries}
    actual={p.stem for p in (root/'web'/'lessons').glob('*.html')}
    if len(entries)!=277 or len(ids)!=277 or ids!=actual:
        raise RuntimeError(f'Catalogue mismatch {ids-actual}; {actual-ids}')
    shutil.copytree(root/'web',public/'web',dirs_exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 1)) as pool:
        report=list(pool.map(lambda e:render(root,public,e),entries))
    (public/'web'/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'已生成 {len(report)} 份完整 HTML 课程；共 {sum(x["frames"] for x in report)} 个讲解单元，{sum(x["code_blocks"] for x in report)} 个代码块，{sum(x["math_elements"] for x in report)} 个数学公式。',flush=True)
