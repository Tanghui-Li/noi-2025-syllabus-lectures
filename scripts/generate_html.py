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
from urllib.parse import unquote, quote
from compose_html import compose
from web_terms import load_guided, load_review, load_glossary, annotate_article
from pdf_web import math_chapters, web_math_tex, pdf_coverage
from layout import TEX, INTRODUCTIONS, SUPPLEMENTS, DATA, PROGRAMS, ASSETS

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


def render_supplement(root, ident, examples):
    path=root/SUPPLEMENTS/f'{ident}.md'
    raw=path.read_text(encoding='utf-8')
    pattern=r'\A### ([^\n]+)\n\n\*\*问题。\*\* ([^\n]+)\n\n\*\*解法与推导。\*\* ([^\n]+)\n\n### 自主练习\n\n([^\n]+)\n\n<details><summary>展开解析</summary><p>(.*?)</p></details>\s*\Z'
    m=re.fullmatch(pattern,raw,re.S)
    if not m:
        raise RuntimeError(f'{ident}: malformed supplemental lesson')
    title,question,answer,exercise,solution=m.groups()
    if min(len(question),len(answer),len(exercise),len(solution))<5 or len(answer)<60:
        raise RuntimeError(f'{ident}: insufficient supplemental explanation')
    worked=(f'<div class="worked-example" id="worked-example"><h3>{escape(title)}</h3>'
            f'<div class="problem"><strong>问题</strong><p>{escape(question)}</p></div>'
            f'<p><strong>解法与推导。</strong>{escape(answer)}</p></div>')
    practice=(f'<p>{escape(exercise)}</p><details><summary>展开解析</summary>'
              f'<p>{escape(html.unescape(solution))}</p></details>')
    program=''
    if ident in examples:
        item=examples[ident]
        code=(root/PROGRAMS/f'{ident}.cpp').read_text(encoding='utf-8')
        cases=[]
        for i,case in enumerate(item['tests'],1):
            cases.append(f'<h4>样例 {i}</h4><div class="sample-grid"><div><strong>输入</strong><pre>{escape(case["input"].rstrip(chr(10)))}</pre></div><div><strong>输出</strong><pre>{escape(case["output"].rstrip(chr(10)))}</pre></div></div>')
        program=(f'<div id="complete-program" class="program-example"><h3>{escape(item["title"])}：完整实现</h3>'
                 f'<h4>输入与约束</h4><p>{escape(item["problem"])}</p>'
                 f'<h4>输出</h4><p>{escape(item["output"])}</p>'+''.join(cases)+
                 f'<h4>C++17 完整实现</h4><div class="code-box"><pre><code class="cpp">{escape(code.rstrip())}</code></pre></div>'
                 f'<p><a href="../programs/{ident}.cpp" download>下载 C++ 源文件</a></p></div>')
    return worked, practice, program, len(raw), int(ident in examples)

def render(root,public,entry,examples,deeper,titles,guided,glossary,review):
    ident,stem=entry
    tex=(root/TEX/(stem+'.tex')).read_text(encoding='utf-8')
    frames=extract(tex)
    path=public/'web'/'lessons'/f'{ident}.html'
    intro=(root/INTRODUCTIONS/f'{ident}.html').read_text(encoding='utf-8').replace('NOI 2025',NAME)
    parts=[]
    snippets={}
    chapter=None
    graphical=[]
    pdf=public/'pdf'/(stem+'.pdf')
    info=subprocess.run(['pdfinfo',str(pdf)],text=True,capture_output=True,check=True).stdout
    page_count=int(re.search(r'^Pages:\s+(\d+)',info,re.M).group(1))
    frame_pages=[]
    # Use actual text and code, not PDF images as the reading surface.
    # Code is extracted before LaTeX conversion to preserve every source character.
    for page,(section,title,body,cover) in enumerate(frames,1):
        if cover:
            continue
        if section!=chapter:
            chapter=section
            parts.append(r'\section{'+section+'}')
        parts.append(r'\subsection{'+title+'}')
        frame_pages.append(page)
        parts.append('NOIPDFFRAMETOKEN'+str(page)+'END')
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
        parts.append(web_math_tex(body))
    result=subprocess.run(['pandoc','-f','latex','-t','html5','--mathml','--wrap=none'],input='\n\n'.join(parts),text=True,encoding='utf-8',capture_output=True,check=True)
    content=result.stdout
    for key,fragment in snippets.items():
        content=content.replace('<p>'+key+'</p>',fragment)
        if key in content:
            content=content.replace(key,fragment)
        if fragment not in content:
            raise RuntimeError(f'{ident}: lost code block {key}')
    for page in frame_pages:
        token='NOIPDFFRAMETOKEN'+str(page)+'END'
        href='../../pdf/'+quote(stem+'.pdf',safe='')
        label='PDF 讲稿'
        if page_count==len(frames):
            href+='#page='+str(page)
            label='PDF 第 '+str(page)+' 页'
        marker=(f'<div class="source-frame" id="pdf-frame-{page}" data-pdf-frame="{page}">'
                f'<a href="{escape(href)}">{label}</a></div>')
        if content.count(token)!=1:
            raise RuntimeError(f'{ident}: missing or duplicate source frame {page}')
        content=content.replace('<p>'+token+'</p>',marker).replace(token,marker)
    if graphical:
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
    worked, exercise, program, supplemental_chars, complete_program = render_supplement(root,ident,examples)
    expanded,math_count=math_chapters(root,ident)
    intro=compose(ident,intro,content,worked,exercise,program,deeper.get(ident),titles,guided.get(ident),review.get(ident),expanded)
    intro, term_count=annotate_article(intro,ident,glossary)
    path.write_text(intro,encoding='utf-8')
    audit=pdf_coverage(pdf,intro,ident,len(frame_pages),page_count)
    return {'id':ident,'chapters':count,'frames':sum(not f[3] for f in frames),'code_blocks':len(snippets),'math_elements':content.count('<math '),'figures':len(graphical),'html_bytes':len(intro.encode()),'pandoc_warnings':result.stderr.strip(),'supplemental_chars':supplemental_chars,'complete_program':complete_program,'extension':int(ident in deeper),'integrated':True,'guided':int(ident in guided),'term_count':term_count,'review':int(ident in review),'pdf_pages':page_count,'pdf_frame_anchors':len(frame_pages),'math_chapters':math_count,'pdf_audit':audit}

def build_html(root,public):
    root,public=Path(root),Path(public)
    index=(public/'index.html').read_text(encoding='utf-8')
    entries=[]
    titles={}
    for row in re.findall(r'<article class="lecture".*?</article>',index,re.S):
        ident=re.search(r'<span class="number">([^<]+)</span>',row).group(1)
        title=re.search(r'<a class="lecture-title" href="([^"]+)">(.*?)</a>',row,re.S)
        pdf=re.findall(r'<a href="([^"]+)"[^>]*>PDF</a>',row)
        if title is None or len(pdf)!=1 or len(re.findall(r'<a\b',row))!=2:
            raise RuntimeError(f'{ident}: expected a linked course title and a single PDF link')
        if title.group(1)!=f'web/lessons/{ident}.html' or not pdf[0].startswith('pdf/'):
            raise RuntimeError(f'{ident}: unexpected catalogue link')
        titles[ident]=html.unescape(re.sub(r'<[^>]+>','',title.group(2)))
        entries.append((ident,unquote(pdf[0][4:]).removesuffix('.pdf')))
    ids={e[0] for e in entries}
    actual={p.stem for p in (root/INTRODUCTIONS).glob('*.html')}
    if len(entries)!=277 or len(ids)!=277 or ids!=actual:
        raise RuntimeError(f'Catalogue mismatch {ids-actual}; {actual-ids}')
    supplemental={p.stem for p in (root/SUPPLEMENTS).glob('*.md')}
    if supplemental!=ids:
        raise RuntimeError(f'Supplement coverage mismatch: {ids-supplemental}; {supplemental-ids}')
    examples=json.loads((root/PROGRAMS/'examples.json').read_text(encoding='utf-8'))
    if not set(examples)<=ids or set(examples)!={p.stem for p in (root/PROGRAMS).glob('*.cpp')}:
        raise RuntimeError('Program coverage mismatch')
    deeper=json.loads((root/DATA/'deeper.json').read_text(encoding='utf-8'))
    if not set(deeper)<=ids or any(len(x['paragraphs'])<3 for x in deeper.values()):
        raise RuntimeError('Invalid extended chapter material')
    guided=load_guided(root,ids)
    review=load_review(root,ids)
    glossary=load_glossary(root,ids)
    # Publish browser assets and downloadable code, not intermediate source data.
    (public/'web'/'lessons').mkdir(parents=True,exist_ok=True)
    (public/'web'/'programs').mkdir(parents=True,exist_ok=True)
    for name in ('course.css','course.js','advanced.js','labs.js','math-labs.js'):
        shutil.copy2(root/ASSETS/name,public/'web'/name)
    for path in (root/PROGRAMS).glob('*.cpp'):
        shutil.copy2(path,public/'web'/'programs'/path.name)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 1)) as pool:
        report=list(pool.map(lambda e:render(root,public,e,examples,deeper,titles,guided,glossary,review),entries))
    print(f'{len(guided)} 讲均包含导学案例与提示练习；其中 {len(review)} 讲新增独立应用分析与练习。',flush=True)
    audits=[x.pop('pdf_audit') for x in report]
    (public/'web'/'pdf-audit.json').write_text(json.dumps(audits,ensure_ascii=False,indent=2),encoding='utf-8')
    comparable=sum(x['status']=='checked' for x in audits)
    compared=sum(p['coverage'] is not None for x in audits for p in x.get('pages',[]))
    print(f'PDF 源稿覆盖检查：{len(audits)} 讲，{sum(x["pdf_pages"] for x in audits)} 页；有可比较文本 {comparable} 讲、{compared} 页；待复查页 {sum(len(x.get("flagged_pages",[])) for x in audits)}。',flush=True)
    unchecked=sum(len(x.get('uncompared_pages',[])) for x in audits)
    print(f'未能进行文本对比的非封面页：{unchecked}；未完成对比的课程：{len(audits)-comparable}。',flush=True)
    if comparable!=len(audits):
        print('PDF 文本覆盖检查未完成：无法提取可比较文本的讲稿需要另行复核。',flush=True)
    (public/'web'/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'新增专题正文 {sum(x["supplemental_chars"] for x in report)} 字符；完整程序 {sum(x["complete_program"] for x in report)} 份。',flush=True)
    print(f'已生成 {len(report)} 份完整 HTML 课程；共 {sum(x["frames"] for x in report)} 个讲解单元，{sum(x["code_blocks"] for x in report)} 个代码块，{sum(x["math_elements"] for x in report)} 个数学公式。',flush=True)
