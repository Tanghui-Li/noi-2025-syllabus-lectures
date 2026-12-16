"""Build-time terminology annotation; shared definitions stay in one registry."""
import html
from html.parser import HTMLParser
import json
import re

PREVIOUS_GUIDED_FILES=('guided-basic.json','guided-advanced.json','guided-more.json','guided-depth.json','guided-depth-advanced.json')
NEW_GUIDED_FILES=('guided-full-basic.json','guided-full-intermediate.json','guided-full-noi.json')
GUIDED_FILES=PREVIOUS_GUIDED_FILES+NEW_GUIDED_FILES
REVIEW_FILES=('review-basic.json','review-intermediate.json','review-noi.json')
GUIDED_FIELDS={'lead','paragraphs','question','hint','answer'}

def load_guided(root,ids):
    guided={}
    errors=[]
    for filename in GUIDED_FILES:
        batch=json.loads((root/'web'/filename).read_text(encoding='utf-8'))
        for ident,item in batch.items():
            prefix=f'{filename}: {ident}'
            if ident in guided or ident not in ids:
                errors.append(prefix+': duplicate or unknown lesson identifier')
                continue
            if not isinstance(item,dict) or set(item)!=GUIDED_FIELDS:
                errors.append(prefix+': invalid fields')
                continue
            # Each current authored batch specifies two paragraphs.
            # Future variable-length batches can define their own schema.
            paragraphs=item['paragraphs']
            if not isinstance(paragraphs,list) or len(paragraphs)!=2:
                errors.append(prefix+': expected exactly two authored paragraphs; inspect possible delimiter damage')
            elif any(not isinstance(p,str) or not p.strip() for p in paragraphs):
                errors.append(prefix+': empty/non-string paragraph')
            for k in ('lead','question','hint','answer'):
                if not isinstance(item[k],str) or not item[k].strip():
                    errors.append(prefix+': invalid '+k)
            guided[ident]=item
    if errors:
        raise RuntimeError('\n'.join(errors))
    if set(guided)!=ids:
        raise RuntimeError(f'Guided coverage mismatch: missing {sorted(ids-set(guided))}')
    return guided

def load_review(root,ids):
    """The previously guided lessons receive an additional topic-specific application."""
    previous=set()
    for name in PREVIOUS_GUIDED_FILES:
        previous.update(json.loads((root/'web'/name).read_text(encoding='utf-8')))
    reviewed={}
    for name in REVIEW_FILES:
        batch=json.loads((root/'web'/name).read_text(encoding='utf-8'))
        for ident,item in batch.items():
            if ident in reviewed or ident not in previous:
                raise RuntimeError(f'{name}: duplicate or unexpected review {ident}')
            if not isinstance(item,dict) or set(item)!={'title','body','question','answer'}:
                raise RuntimeError(f'{ident}: invalid review fields')
            if any(not isinstance(v,str) or not v.strip() for v in item.values()) or len(item['body'])<60:
                raise RuntimeError(f'{ident}: incomplete review content')
            reviewed[ident]=item
    if set(reviewed)!=previous or not previous<=ids:
        raise RuntimeError(f'Review coverage mismatch: {sorted(previous-set(reviewed))}')
    return reviewed

def load_glossary(root,ids):
    entries=json.loads((root/'web'/'glossary.json').read_text(encoding='utf-8'))
    aliases={}
    errors=[]
    for item in entries:
        if set(item)!={'lesson','aliases','definition'}:
            errors.append('invalid glossary fields')
            continue
        words=item['aliases']
        if item['lesson'] not in ids or not isinstance(words,list) or not words or not isinstance(item['definition'],str) or not item['definition'].strip():
            errors.append(f'invalid glossary entry {item!r}')
            continue
        for word in words:
            if not isinstance(word,str) or not word.strip() or word in aliases:
                errors.append(f'duplicate or invalid glossary alias {word!r}')
                continue
            aliases[word]=item
    if errors:
        raise RuntimeError('\n'.join(errors))
    # Longest match first, with identifier boundaries for ASCII aliases.
    # Matching is case-sensitive: bit and BIT have different meanings.
    def pattern(word):
        left=r'(?<![A-Za-z0-9_])' if re.match(r'[A-Za-z0-9_]',word) else ''
        right=r'(?![A-Za-z0-9_])' if re.search(r'[A-Za-z0-9_]$',word) else ''
        return left+re.escape(word)+right
    rx=re.compile('|'.join(pattern(w) for w in sorted(aliases,key=lambda s:(-len(s),s))))
    return aliases,rx

class Annotator(HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    BLOCK={'p','li','td','th','dd','dt'}
    SKIP={'a','pre','code','math','svg','script','style','nav','summary','figure','figcaption','h1','h2','h3','h4','h5','h6','textarea','button','select'}
    def __init__(self,ident,glossary):
        super().__init__(convert_charrefs=False)
        self.ident=ident
        self.aliases,self.rx=glossary
        self.parts=[]
        self.stack=[]
        self.seen=set()
        self.reference=False
        self.heading=False

    def handle_starttag(self,tag,attrs):
        self.parts.append(self.get_starttag_text())
        if tag=='h2':
            self.reference=False
            self.heading=True
        if tag not in self.VOID:
            self.stack.append([tag,[]])

    def handle_startendtag(self,tag,attrs):
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self,tag):
        # HTML generated by the textbook builder has explicit block endings.
        # Leave unrelated markup intact rather than synthesizing missing tags.
        if self.stack and self.stack[-1][0]==tag:
            _,notes=self.stack.pop()
            if notes:
                self.parts.append('<span class="term-explanations">'+''.join(notes)+'</span>')
        else:
            for i in range(len(self.stack)-1,-1,-1):
                if self.stack[i][0]==tag:
                    _,notes=self.stack[i]
                    if notes:
                        self.parts.append('<span class="term-explanations">'+''.join(notes)+'</span>')
                    del self.stack[i:]
                    break
        if tag=='h2':
            self.heading=False
        self.parts.append('</'+tag+'>')

    def handle_data(self,data):
        if self.heading and data.strip().startswith(('参考','相关知识点')):
            self.reference=True
        if self.reference or any(t in self.SKIP for t,_ in self.stack):
            self.parts.append(data)
            return
        block=next((f for f in reversed(self.stack) if f[0] in self.BLOCK),None)
        if block is None:
            self.parts.append(data)
            return

        def annotate(match):
            word=match.group()
            item=self.aliases[word]
            key=item['aliases'][0]
            if key in self.seen:
                return word
            self.seen.add(key)
            label=html.escape(word)
            definition=html.escape(item['definition'])
            if item['lesson']!=self.ident:
                href=item['lesson']+'.html'
                mark=f'<a class="term-first" href="{href}" title="{definition}">{label}</a>'
                source=f' <a class="term-source" href="{href}">详见本术语课程</a>'
            else:
                mark=f'<span class="term-first" title="{definition}">{label}</span>'
                source=''
            block[1].append(f'<span class="term-explanation"><strong>{label}：</strong>{definition}{source}</span>')
            return mark

        self.parts.append(self.rx.sub(annotate,data))

    def handle_entityref(self,name):
        self.parts.append('&'+name+';')

    def handle_charref(self,name):
        self.parts.append('&#'+name+';')

    def handle_comment(self,data):
        self.parts.append('<!--'+data+'-->')

    def handle_decl(self,decl):
        self.parts.append('<!'+decl+'>')

    def handle_pi(self,data):
        self.parts.append('<?'+data+'>')

def annotate_article(page,ident,glossary):
    marker=r'<article class="reading textbook">.*?</article>'
    found=list(re.finditer(marker,page,re.S))
    if len(found)!=1:
        raise ValueError(f'{ident}: expected exactly one textbook article')
    m=found[0]
    parser=Annotator(ident,glossary)
    parser.feed(m.group())
    parser.close()
    article=''.join(parser.parts)
    return page[:m.start()]+article+page[m.end():],len(parser.seen)
