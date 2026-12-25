"""HTML-only expansion and source/PDF coverage diagnostics."""
import re
import subprocess
import unicodedata
from layout import MATH
from html.parser import HTMLParser

MATH_IDS={'1.5.2.1','1.5.2.2','2.5.1.1','2.5.1.2'}
MATH_REFS={
    '1':('人教版初中数学（依据2022年版课程标准修订）','https://www.pep.com.cn/rjyc/kcjc/gjkc/rjbjc/'),
    '2':('人教B版高中数学（2019年审定）','https://www.pep.com.cn/gzsxb/'),
}

def web_math_tex(body):
    # Pandoc's math reader cannot parse these presentation-only legacy commands.
    # Keep the mathematical content, stripping slide-specific highlighting only.
    body=re.sub(r'\\color\{(?:blue|red|green|black)\}', '',body)
    body=re.sub(r'\{\\rm\s+([A-Za-z]+)\}',r'{\\mathrm{\1}}',body)
    return body

def math_chapters(root,ident):
    if ident not in MATH_IDS:
        return '',0
    path=root/MATH/f'{ident}.md'
    raw=path.read_text(encoding='utf-8')
    result=subprocess.run(['pandoc','-f','markdown+tex_math_dollars','-t','html5','--mathml','--wrap=none'],
                          input=raw,text=True,encoding='utf-8',capture_output=True,check=True)
    if result.stderr.strip():
        raise RuntimeError(f'{ident}: mathematics chapter conversion: {result.stderr}')
    count=0
    def heading(m):
        nonlocal count
        count+=1
        return f'<h2 class="chapter" id="math-{count}">{m.group(1)}</h2>'
    content=re.sub(r'<h2(?: [^>]*)?>(.*?)</h2>',heading,result.stdout,flags=re.S)
    if count<7 or content.count('<math ')<10:
        raise RuntimeError(f'{ident}: insufficient mathematics chapter content')
    return content,count

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):
            self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style'):
            self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip:
            self.parts.append(data)

def chinese_runs(s):
    # PDF font encoding and layout may split Chinese text by whitespace.
    # This is a diagnostic for likely missing prose, not an exact proof of fidelity.
    s=unicodedata.normalize('NFKC',s)
    s=re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])','',s)
    return re.findall(r'[\u3400-\u9fff]{6,}',s)

def pdf_coverage(pdf,page,ident,source_frames,physical_pages):
    parsed=Text()
    parsed.feed(page)
    text=''.join(parsed.parts)
    corpus=''.join(chinese_runs(text))
    candidates=[]
    failures=[]
    for mode in ('-layout','-raw',''):
        try:
            extracted=subprocess.run(['pdftotext','-enc','UTF-8',*([mode] if mode else []),str(pdf),'-'],
                                     text=True,encoding='utf-8',errors='replace',
                                     capture_output=True,check=True).stdout
        except subprocess.CalledProcessError as e:
            failures.append(e.stderr[:300])
            continue
        pages=extracted.split('\f')
        if pages and not pages[-1].strip():
            pages.pop()
        comparable=sum(len(chinese_runs(t))>0 for t in pages[1:])
        candidates.append((comparable,sum(len(r) for t in pages[1:] for r in chinese_runs(t)),mode,pages))
        if comparable>=physical_pages-1:
            break
    if not candidates:
        return {'id':ident,'source_frames':source_frames,'pdf_pages':physical_pages,
                'status':'text-extraction-failed','diagnostic':'; '.join(failures),
                'uncompared_pages':list(range(2,physical_pages+1)),'pages':[]}
    _,_,mode,pages=max(candidates,key=lambda c:c[:2])
    text_chars=sum(len(p.strip()) for p in pages[1:])
    cjk_chars=sum(len(re.findall(r'[\u3400-\u9fff]',p)) for p in pages[1:])
    details=[]
    for i,p in enumerate(pages,1):
        if i==1: # the title page contains no instructional body
            continue
        runs=chinese_runs(p)
        phrases=list(dict.fromkeys(r[j:j+6] for r in runs for j in range(0,len(r)-5,3)))
        found=sum(x in corpus for x in phrases)
        score=round(found/len(phrases),3) if phrases else None
        missing=[r for r in runs if len(r)>=10 and r not in corpus][:4]
        details.append({'page':i,'phrases':len(phrases),'found':found,'coverage':score,
                        'unmatched_examples':missing if score is not None and score<0.85 else []})
    total=sum(x['phrases'] for x in details)
    hit=sum(x['found'] for x in details)
    return {'id':ident,'source_frames':source_frames,'pdf_pages':physical_pages,
            'extracted_pages':len(pages),'extraction_mode':mode or 'default','status':'checked' if total else 'no-comparable-chinese-text',
            'extracted_noncover_characters':text_chars,'extracted_noncover_cjk_characters':cjk_chars,
            'uncompared_pages':sorted(set(range(2,physical_pages+1))-{x['page'] for x in details if x['phrases']}),
            'phrase_coverage':round(hit/total,3) if total else None,
            'flagged_pages':[x for x in details if x['coverage'] is not None and x['coverage']<0.85],
            'pages':details}
