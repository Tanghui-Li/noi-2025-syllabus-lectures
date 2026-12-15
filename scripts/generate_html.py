#!/usr/bin/env python3
"""Build an accessible HTML reading edition from every standalone Beamer lecture."""
import concurrent.futures
import html
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote, unquote

CSS = """
:root{color-scheme:light;--bg:#f5f7fb;--paper:#fff;--text:#18283a;--muted:#526477;--accent:#176458;--line:#dce5ec;--soft:#e7f3ef;--code:#f0f4f8}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:1rem}body{margin:0;background:var(--bg);color:var(--text);font:17px/1.85 system-ui,-apple-system,"Microsoft YaHei","Noto Sans CJK SC",sans-serif}a{color:var(--accent);text-underline-offset:3px}button{font:inherit;cursor:pointer}a:focus-visible,button:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.top{background:#103c3b;color:#fff}.top .inner{max-width:1200px;margin:auto;padding:15px 24px;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}.top a{color:#d7f4e9;text-decoration:none}.top span{font-weight:650}
.hero{max-width:1200px;margin:0 auto;padding:38px 24px 25px}.eyebrow{font-size:13px;font-weight:700;letter-spacing:.06em;color:var(--accent)}h1{font-size:clamp(27px,4vw,43px);line-height:1.3;overflow-wrap:anywhere;margin:10px 0 14px}.actions{display:flex;gap:16px;flex-wrap:wrap;font-size:14px}.actions a{padding:5px 0}
.layout{max-width:1200px;margin:auto;padding:0 24px 44px;display:grid;grid-template-columns:240px minmax(0,1fr);gap:30px;align-items:start}.toc{position:sticky;top:15px;max-height:calc(100vh - 30px);overflow:auto;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:18px;font-size:14px}.toc a{display:block;text-decoration:none;color:var(--text);padding:4px 0}.toc a:hover{color:var(--accent)}.toc b{display:block;color:var(--accent);margin-bottom:8px}.toc .sub{padding-left:12px;color:var(--muted);font-size:13px;line-height:1.55}.article{min-width:0;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:26px 36px 35px}.chapter{font-size:25px;line-height:1.4;border-bottom:2px solid var(--soft);padding-bottom:8px;color:var(--accent);margin:38px 0 20px}.chapter:first-child{margin-top:0}.frame{margin:0 0 26px;scroll-margin-top:16px}.frame h3{font-size:19px;line-height:1.55;margin:0 0 12px}.frame p{margin:10px 0}.frame ul,.frame ol{padding-left:1.55em;margin:10px 0}.frame li+li{margin-top:5px}pre{position:relative;background:var(--code);border:1px solid var(--line);padding:15px;border-radius:8px;overflow:auto;line-height:1.55;font:14px/1.65 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre;tab-size:4}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.91em;overflow-wrap:anywhere}pre code{font-size:inherit;overflow-wrap:normal}.code-wrap{position:relative}.copy{position:absolute;right:8px;top:8px;font-size:12px;border:1px solid var(--line);border-radius:5px;background:var(--paper);color:var(--accent);padding:4px 9px;z-index:1}.code-wrap pre{padding-top:38px}math[display="block"]{display:block;overflow-x:auto;padding:9px 0}table{border-collapse:collapse;width:max-content;max-width:100%;font-size:15px;margin:15px 0}td,th{border:1px solid var(--line);padding:7px 10px}th{background:var(--soft)}.table-wrap{overflow:auto}.block,.exampleblock,.alertblock{background:var(--soft);border-left:4px solid var(--accent);padding:9px 16px;border-radius:4px;margin:14px 0}.block span:first-child,.exampleblock span:first-child,.alertblock span:first-child{font-weight:700}.columns{display:flex;gap:16px;flex-wrap:wrap}.column{flex:1;min-width:180px}.slide-figure{margin:16px 0}.slide-figure img{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:8px}.slide-figure figcaption{font-size:13px;color:var(--muted);margin-top:5px}.fallback{font-size:13px;color:var(--muted)}details{margin:15px 0}summary{cursor:pointer;color:var(--accent)}.pager{display:flex;justify-content:space-between;gap:18px;margin-top:35px;border-top:1px solid var(--line);padding-top:18px;font-size:14px}.pager a{max-width:48%;overflow-wrap:anywhere}.footer{border-top:1px solid var(--line);padding:20px 24px;text-align:center;font-size:13px;color:var(--muted)}
@media(max-width:800px){.layout{display:block;padding:0 14px 28px}.toc{position:static;max-height:350px;margin-bottom:16px}.hero{padding:26px 16px}.article{padding:20px 18px}.top .inner{padding:12px 16px}.chapter{font-size:22px}}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#141d26;--paper:#202b35;--text:#e7eef3;--muted:#b5c3d0;--accent:#91ddc5;--line:#3a4855;--soft:#283e40;--code:#15202a}}
@media print{.top,.toc,.actions,.pager,.copy,.footer{display:none}.layout{display:block;padding:0}.hero{padding:0}.article{border:0;padding:0}.frame h3,.chapter{break-after:avoid}.slide-figure{break-inside:avoid}body{background:#fff;color:#000}}
"""
JS = """
document.querySelectorAll('pre').forEach(pre=>{
  const wrap=document.createElement('div');wrap.className='code-wrap';
  pre.before(wrap);wrap.append(pre);
  const button=document.createElement('button');button.className='copy';button.type='button';button.textContent='复制代码';
  button.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(pre.innerText);button.textContent='已复制';setTimeout(()=>button.textContent='复制代码',1600)}catch(e){const range=document.createRange();range.selectNodeContents(pre);const s=getSelection();s.removeAllRanges();s.addRange(range);button.textContent='已选中代码';}});
  wrap.prepend(button);
});
document.querySelectorAll('.article table').forEach(t=>{const w=document.createElement('div');w.className='table-wrap';t.before(w);w.append(t)});
"""

def esc(s):
    return html.escape(str(s), quote=True)

def group(s, pos, opener='{', closer='}'):
    """Read one balanced TeX argument, leaving subsequent content untouched."""
    if pos >= len(s) or s[pos] != opener:
        return None, pos
    depth = 1
    i = pos + 1
    while i < len(s):
        if s[i] == '\\':
            i += 2
            continue
        if s[i] == opener:
            depth += 1
        elif s[i] == closer:
            depth -= 1
            if depth == 0:
                return s[pos+1:i], i+1
        i += 1
    raise ValueError('Unbalanced TeX argument')

def frames(source):
    if r'\begin{document}' not in source:
        raise ValueError('Missing document environment')
    body = source.split(r'\begin{document}', 1)[1].rsplit(r'\end{document}', 1)[0]
    token = re.compile(r'\\section\*?\s*\{|\\begin\s*\{frame\}')
    pos = 0
    section = '正文'
    result = []
    while (m := token.search(body, pos)):
        if m.group().startswith(r'\section'):
            section, pos = group(body, m.end()-1)
            continue
        start = m.end()
        end = re.search(r'\\end\s*\{frame\}', body[start:])
        if end is None:
            raise ValueError('Unclosed frame')
        raw = body[start:start+end.start()]
        pos = start+end.end()
        i = len(raw)-len(raw.lstrip())
        # Optional overlay and frame options precede the title.
        for opening, closing in (('<','>'),('[',']'),('<','>')):
            if i < len(raw) and raw[i] == opening:
                _, i = group(raw, i, opening, closing)
                i += len(raw[i:])-len(raw[i:].lstrip())
        title, j = group(raw, i)
        if title is not None:
            raw = raw[j:]
        else:
            ft = re.match(r'\s*\\frametitle\s*\{', raw)
            if ft:
                title, j = group(raw, ft.end()-1)
                raw = raw[j:]
        result.append((section, title or '正文', raw.strip()))
    if not result:
        raise ValueError('No frames')
    return result

def title_text(s):
    # Keep chapter/frame labels legible without injecting TeX markup.
    s = re.sub(r'\\(?:textbf|texttt|emph|textit)\{([^{}]*)\}', r'\1', s)
    return s.replace(r'\&','&').replace(r'\%','%').replace(r'\_','_').replace(r'\#','#')

def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, encoding='utf-8', **kwargs)

def convert(raw):
    # Remove only environments represented by an original slide image below.
    clean = re.sub(r'\\begin\{(?:tikzpicture|pgfpicture)\}.*?\\end\{(?:tikzpicture|pgfpicture)\}', '', raw, flags=re.S)
    clean = re.sub(r'\\includegraphics(?:\[[^\]]*\])?\{[^{}]*\}', '', clean)
    clean = re.sub(r'\\pause(?:\[[^\]]*\])?', '', clean)
    p = run(['pandoc','--from=latex','--to=html5','--mathml','--wrap=none'], input=clean)
    return p.stdout.strip(), p.stderr.strip()

def page_count(pdf):
    out = run(['pdfinfo', str(pdf)]).stdout
    return int(re.search(r'^Pages:\s+(\d+)', out, re.M).group(1))

def slide_image(pdf, page, assets, ident):
    stem = f'{ident}-{page:03d}'
    dest = assets / stem
    run(['pdftocairo','-f',str(page),'-l',str(page),'-r','144','-png','-singlefile',str(pdf),str(dest)])
    if not dest.with_suffix('.png').is_file():
        # with_suffix would strip the dotted course number: use the actual path.
        if not Path(str(dest)+'.png').is_file():
            raise RuntimeError('Slide image not created')
    return 'assets/'+quote(stem+'.png')

def figure(src, page, title):
    return f'<figure class="slide-figure"><img loading="lazy" src="{esc(src)}" alt="{esc(title)}（原讲稿第 {page} 页）"><figcaption>原讲稿 · 第 {page} 页</figcaption></figure>'

def catalogue(index):
    entries = []
    for m in re.finditer(r'<article class="lecture" data-level="(\d+)" data-difficulty="(\d+)"[^>]*>.*?<span class="number">([^<]+)</span><a class="lecture-title" href="pdf/([^"]+)"[^>]*>(.*?)</a>', index, re.S):
        level, difficulty, ident, pdf, title = m.groups()
        stem = unquote(pdf).removesuffix('.pdf')
        entries.append(dict(level=int(level), difficulty=int(difficulty), id=ident, title=html.unescape(title), stem=stem))
    if not entries or len({e['id'] for e in entries}) != len(entries):
        raise RuntimeError('Course catalogue is empty or contains duplicate IDs')
    return entries

def url(e):
    return quote(e['stem']+'.html')

def render_one(item, entries, root, public, output, assets):
    e = entries[item]
    ident, title, stem = e['id'], e['title'], e['stem']
    source = (root/(stem+'.tex')).read_text(encoding='utf-8')
    fs = frames(source)
    pdf = public/'pdf'/(stem+'.pdf')
    pages = page_count(pdf)
    rendered, toc = [], []
    chapter, chapter_num, fallback, warnings = None, 0, 0, []
    mismatch = pages != len(fs)
    risky = re.compile(r'\\(?:begin\{(?:tikzpicture|pgfpicture|picture|columns|column|overprint|overlayarea|algorithmic|algorithm|alignat\*?|array|cases)\}|includegraphics|onslide|only|uncover|visible|pause|verb\b|resizebox|scalebox|newcommand|draw\b|node\b)')
    for i, (section, heading, raw) in enumerate(fs, 1):
        if r'\titlepage' in raw and not raw.replace(r'\titlepage','').strip():
            continue
        section, heading = title_text(section), title_text(heading)
        if section != chapter:
            chapter = section
            chapter_num += 1
            rendered.append(f'<h2 class="chapter" id="s{chapter_num}">{esc(section)}</h2>')
            toc.append(f'<a href="#s{chapter_num}">{esc(section)}</a>')
        toc.append(f'<a class="sub" href="#f{i}">{esc(heading)}</a>')
        try:
            content, warning = convert(raw)
        except subprocess.CalledProcessError as error:
            content, warning = '', error.stderr
        needs_image = bool(risky.search(raw) or warning or not content)
        if warning:
            warnings.append({'frame':i,'message':warning[:1000]})
        # Preserve original diagrams, unsupported environments and any conversion warnings.
        if needs_image:
            fallback += 1
            if not mismatch:
                content += figure(slide_image(pdf,i,assets,ident),i,heading)
            else:
                content += '<p class="fallback">原讲稿图示见本页末尾的幻灯片附录。</p>'
            if not content.strip():
                content = '<p>请参阅原讲稿。</p>'
        rendered.append(f'<section class="frame" id="f{i}"><h3>{esc(heading)}</h3>{content}</section>')
    if not rendered:
        raise RuntimeError(f'{ident}: no readable content')
    if mismatch:
        # Frame/page correspondence is ambiguous for Beamer overlays. Retain every
        # original slide, so no diagram, overlay or continuation is omitted.
        toc.append('<a href="#slides">原讲稿幻灯片</a>')
        rendered.append('<h2 class="chapter" id="slides">原讲稿幻灯片</h2><details><summary>查看完整幻灯片</summary>')
        for page in range(1,pages+1):
            rendered.append(figure(slide_image(pdf,page,assets,ident),page,title))
        rendered.append('</details>')
    prev = f'<a href="{esc(url(entries[item-1]))}">← {esc(entries[item-1]["title"])}</a>' if item else '<span></span>'
    nxt = f'<a href="{esc(url(entries[item+1]))}">{esc(entries[item+1]["title"])} →</a>' if item+1<len(entries) else '<span></span>'
    level = {1:'入门级',2:'提高级',3:'NOI 级'}[e['level']]
    if e['difficulty'] == 10:
        level += ' · CTS 知识范围'
    pdf_url, tex_url = '../pdf/'+quote(stem+'.pdf'), '../'+quote(stem+'.tex')
    doc = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(title)} · NOI 2025 信息学竞赛讲稿"><title>{esc(title)} | NOI 2025</title><link rel="stylesheet" href="lecture.css"></head>
<body><header class="top"><div class="inner"><span>NOI 2025 / 讲稿库</span><a href="../index.html">全部知识点</a></div></header>
<div class="hero"><div class="eyebrow">{esc(level)} · {esc(ident)} · 难度 {e['difficulty']}</div><h1>{esc(title)}</h1><div class="actions"><a href="{esc(pdf_url)}">原版 PDF</a><a href="{esc(tex_url)}" download>下载 TeX</a><a href="../index.html">课程目录</a></div></div>
<div class="layout"><nav class="toc" aria-label="本讲目录"><b>本讲目录</b>{''.join(toc)}</nav><main class="article">{''.join(rendered)}<nav class="pager" aria-label="相邻课程">{prev}{nxt}</nav></main></div>
<footer class="footer">NOI 2025 · 独立教学资料</footer><script src="lecture.js" defer></script></body></html>'''
    (output/(stem+'.html')).write_text(doc, encoding='utf-8')
    return {'id':ident, 'frames':len(fs), 'pdf_pages':pages, 'visual_fallbacks':fallback, 'page_count_mismatch':mismatch, 'warnings':warnings}

def build_html(root, public):
    root, public = Path(root), Path(public)
    index_path = public/'index.html'
    index = index_path.read_text(encoding='utf-8')
    entries = catalogue(index)
    actual = {p.stem for p in root.glob('*.tex')}
    expected = {e['stem'] for e in entries}
    if actual != expected:
        raise RuntimeError(f'Catalogue/source mismatch: {actual-expected}; {expected-actual}')
    output = public/'html'
    assets = output/'assets'
    assets.mkdir(parents=True, exist_ok=True)
    (output/'lecture.css').write_text(CSS, encoding='utf-8')
    (output/'lecture.js').write_text(JS, encoding='utf-8')
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8,os.cpu_count() or 1)) as pool:
        report = list(pool.map(lambda i:render_one(i,entries,root,public,output,assets),range(len(entries))))
    # The original catalogue remains authoritative. Add the HTML entry to each row
    # and make the title open the reading edition while keeping its PDF links.
    def add_link(m):
        row = m.group(0)
        title = re.search(r'<a class="lecture-title" href="pdf/([^"]+)"[^>]*>',row)
        if not title:
            raise RuntimeError('Missing lecture title in catalogue row')
        target = 'html/'+title.group(1).removesuffix('.pdf')+'.html'
        row = row[:title.start()]+f'<a class="lecture-title" href="{target}">'+row[title.end():]
        return row.replace('<div class="links">',f'<div class="links"><a href="{target}">HTML</a>',1)
    index, n = re.subn(r'<article class="lecture".*?</article>',add_link,index,flags=re.S)
    if n != len(entries):
        raise RuntimeError(f'Expected {len(entries)} catalogue entries, got {n}')
    index = index.replace('提供 PDF 与 Beamer TeX 源文件。','提供 HTML 在线阅读、PDF 与 Beamer TeX 源文件。')
    index = index.replace('grid-template-columns:88px minmax(0,1fr) 125px auto','grid-template-columns:88px minmax(0,1fr) 100px auto')
    index = index.replace('.links{display:flex;gap:14px;', '.links{display:flex;flex-wrap:wrap;gap:12px;')
    index_path.write_text(index, encoding='utf-8')
    files = list(output.glob('*.html'))
    if len(files) != len(entries) or any(not (output/(e['stem']+'.html')).is_file() for e in entries):
        raise RuntimeError('HTML output coverage check failed')
    (output/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'HTML: {len(files)} lectures, {sum(x["frames"] for x in report)} frames, {sum(x["visual_fallbacks"] for x in report)} visual fallback frames.',flush=True)
