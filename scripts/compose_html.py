"""Compose one continuous textbook article from the lecture's native HTML."""
import html
from pdf_web import MATH_REFS
import re

# Route supplemental material into the closest substantive chapter. Keywords
# match the original chapter titles, preserving the source lecture sequence.
PLACEMENT = {
    '1.2.2.1': ('类型', '范围', '运算'),
    '1.2.11.1': ('对象', '地址', '访问'),
    '1.3.3.3': ('构造', '编码', '贪心'),
    '1.4.3.4': ('二分答案', '二分', '应用'),
    '1.4.9.3': ('背包', '优化', '转移'),
    '2.3.1.3': ('窗口', '队列', '应用'),
    '2.3.3.2': ('操作', '查询', '扩展'),
    '2.3.3.3': ('区间维护', '懒标记'),
    '2.3.3.4': ('操作', '字典树', '应用'),
    '2.4.4.2': ('划分', '快速排序', '实现'),
    '2.4.5.1': ('匹配', '前缀函数'),
    '2.4.5.2': ('半径', '算法', '应用'),
    '2.4.7.2': ('Dijkstra', '单源', '松弛'),
    '2.4.7.8': ('缩点', '强连通', '应用'),
    '2.4.8.3': ('状态', '模型', '转移'),
    '2.5.2.8': ('非互质', '扩展', '合并'),
    '3.2.2.1': ('路径', '树链', '操作'),
    '3.2.2.2': ('access', '操作', '动态树'),
    '3.2.4.1': ('版本', '持久化', '修改'),
    '3.3.1.2': ('莫队', '离线', '应用'),
    '3.3.2.3': ('失败', '匹配', '应用'),
    '3.3.2.4': ('LCP', '应用', '后缀'),
    '3.3.2.6': ('应用', '状态', '自动机'),
    '3.3.3.4': ('最大流建模', '流量', 'Dinic'),
    '3.3.4.2': ('区间', '优化', '模型'),
    '3.4.2.4': ('应用', '反演', '求和'),
    '3.4.4.4': ('实现与应用', 'FFT推导', '卷积'),
    '3.4.8.4': ('队列', '算法', '半平面'),
}
# A separate choice for a few examples/demonstrations where the introductory
# case belongs earlier than the advanced application.
DEMO_PLACEMENT = {
    '1.3.3.3': ('构造', '编码'),
    '1.4.3.4': ('二分答案', '二分'),
    '1.4.9.3': ('转移', '背包'),
    '2.3.1.3': ('窗口', '队列'),
    '2.3.1.5': ('查询', '构建'),
    '2.3.3.2': ('操作', '查询'),
    '2.3.3.3': ('区间维护', '结构'),
    '2.4.5.1': ('匹配与证明', '匹配', '前缀函数'),
    '2.4.5.2': ('半径', '算法'),
    '3.3.2.1': ('Z', '匹配', '扩展'),
    '3.3.2.2': ('状态', '自动机'),
    '3.3.2.4': ('LCP', '后缀'),
    '3.3.3.4': ('流量与残量网络', '残量'),
    '3.4.1.2': ('大步', '算法'),
    '3.4.3.4': ('线性基', '异或'),
    '3.4.4.4': ('卷积与变换', 'FFT推导'),
    '3.4.2.7': ('解码', '序列'),
}
RELATED = {
    '1.2.11.1': ('1.2.9.2','1.2.11.2','1.2.11.5','1.3.1.1'),
    '1.3.3.3': ('1.4.3.1','2.3.3.1','2.3.1.4'),
    '1.4.3.4': ('1.4.3.1','1.4.3.5','2.2.2.7'),
    '1.4.9.3': ('1.4.9.1','2.2.2.6','2.4.8.4'),
    '2.3.1.3': ('1.4.4.1','2.3.1.2','2.4.8.4'),
    '2.3.1.5': ('1.4.3.5','2.3.3.3','2.4.7.12'),
    '2.3.3.2': ('1.4.4.2','2.3.3.3','2.4.2.1'),
    '2.3.3.3': ('1.4.4.1','2.3.3.2','3.2.4.1','3.2.2.1'),
    '2.3.3.4': ('1.2.8.2','3.3.2.3','3.3.2.5'),
    '2.4.5.1': ('1.2.8.2','3.3.2.1','3.3.2.3'),
    '2.4.5.2': ('2.4.5.1','3.3.2.1'),
    '2.4.7.2': ('1.4.7.2','2.3.1.4','2.4.7.4','2.4.7.3'),
    '2.4.7.8': ('2.3.4.5','2.4.7.5','3.3.3.3'),
    '2.4.8.3': ('1.2.4.6','2.2.2.6','3.3.4.1'),
    '2.5.2.8': ('2.5.2.5','2.5.2.6','2.5.2.7'),
    '3.2.2.1': ('2.4.7.12','2.3.3.3','3.2.2.2'),
    '3.2.2.2': ('2.3.3.6','3.2.2.1'),
    '3.2.4.1': ('2.3.3.3','2.4.2.1','3.2.4.2'),
    '3.3.1.2': ('3.3.1.1','2.3.2.1','3.3.1.3'),
    '3.3.2.1': ('2.4.5.1','3.3.2.4'),
    '3.3.2.3': ('2.3.3.4','2.4.5.1','3.3.2.2'),
    '3.3.2.4': ('2.4.4.5','2.3.1.5','3.3.2.6'),
    '3.3.2.6': ('3.3.2.2','3.3.2.4','3.3.2.5'),
    '3.3.3.3': ('2.4.7.8','2.4.7.5'),
    '3.3.3.4': ('1.4.7.2','2.4.7.2','3.3.3.6','3.3.3.7'),
    '3.3.4.2': ('2.4.8.4','1.4.9.4','3.3.4.1'),
    '3.4.2.4': ('3.4.1.3','1.5.3.6','2.5.3.8'),
    '3.4.4.4': ('3.4.1.1','3.4.2.3','2.5.2.8'),
    '3.4.8.4': ('2.5.4.2','3.4.8.1','3.4.8.3'),
}

def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def compose(ident, intro, content, worked, exercise, program, deeper, titles, guided=None, review=None, expanded=''):
    pattern = (r'<section><h2>原理</h2>(.*?)</section>\s*'
               r'<section><h2>实例与推演</h2>(.*?)</section>\s*'
               r'<section><h2>随堂练习</h2>(.*?)</section>')
    old = re.search(pattern, intro, re.S)
    if old is None:
        raise ValueError(f'{ident}: intro structure differs from the lecture template')
    principle, example, quick_exercise = old.groups()
    guided_practice = ''
    if guided:
        principle = ('<p class="opening-question" id="guided-intro">'+html.escape(guided['lead'])+'</p>'+principle)
        walkthrough = ('<div class="guided-example" id="guided-example"><p class="example-label">再试着推演一次</p>'+
                       ''.join('<p>'+html.escape(p)+'</p>' for p in guided['paragraphs'])+'</div>')
        marker = '<div data-demo='
        if marker not in example:
            raise ValueError(f'{ident}: guided example has no insertion point')
        example = example.replace(marker, walkthrough+marker, 1)
        guided_practice = ('<li id="guided-practice"><p>'+html.escape(guided['question'])+'</p>'
                           '<details><summary>给我一点提示</summary><p>'+html.escape(guided['hint'])+'</p></details>'
                           '<details><summary>看看答案</summary><p>'+html.escape(guided['answer'])+'</p></details></li>')
    heads = list(re.finditer(r'<h2 class="chapter" id="([^"]+)">(.*?)</h2>', content, re.S))
    if not heads:
        raise ValueError(f'{ident}: no native article chapters')
    chapters = []
    for i, m in enumerate(heads):
        end = heads[i+1].start() if i+1<len(heads) else len(content)
        chapters.append({'anchor':m[1], 'label':m[2], 'heading':m.group(),
                         'body':content[m.end():end], 'extra':[]})
    substantive = [c for c in chapters if not plain(c['label']).startswith('参考')]
    refs = [c for c in chapters if plain(c['label']).startswith('参考')]
    if not substantive:
        raise ValueError(f'{ident}: no substantive chapter')

    def choose(keywords, default):
        for word in keywords:
            for c in substantive:
                if word.lower() in plain(c['label']).lower():
                    return c
        return default

    # The concise explanation becomes an unheaded lead-in. The existing example
    # and its live demo are part of the relevant chapter, not a second preface.
    demo_chapter = choose(DEMO_PLACEMENT.get(ident, ()), substantive[0])
    demo_chapter['extra'].append('<div class="embedded-example"><p class="example-label">示例</p>'+example+'</div>')
    if deeper:
        target=choose(PLACEMENT.get(ident, ()), substantive[-1])
        target['extra'].append(
            '<div class="extension"><h3 id="extension">'+html.escape(deeper['title'])+'</h3>'+
            ''.join('<p>'+html.escape(p)+'</p>' for p in deeper['paragraphs'])+'</div>')
    # Worked examples belong to the application/implementation chapter when it
    # exists; otherwise they follow the last explanatory chapter.
    application=choose(('例题','应用','练习','实现','模型'),substantive[-1])
    application['extra'].append(worked)
    review_practice=''
    if review:
        application['extra'].append(
            '<div class="extension" id="review-example"><p class="example-label">进一步思考</p><h3>'+html.escape(review['title'])+'</h3>'
            '<p>'+html.escape(review['body'])+'</p></div>')
        review_practice=('<li id="review-practice"><p>'+html.escape(review['question'])+'</p>'
                         '<details><summary>展开解析</summary><p>'+html.escape(review['answer'])+'</p></details></li>')
    if program:
        application['extra'].append(program)

    toc=[]
    chunks=[]
    def emit(c):
        toc.append(f'<a href="#{c["anchor"]}">{c["label"]}</a>')
        return '<section class="lesson-chapter">'+c['heading']+c['body']+''.join(c['extra'])+'</section>'
    for i,c in enumerate(substantive):
        chunks.append(emit(c))
        if i==0 and expanded:
            # Follow the brief original introduction with the full textbook units.
            # All original PDF-source chapters remain in the reading flow.
            math_heads=list(re.finditer(r'<h2 class="chapter" id="([^"]+)">(.*?)</h2>',expanded,re.S))
            for j,m in enumerate(math_heads):
                end=math_heads[j+1].start() if j+1<len(math_heads) else len(expanded)
                toc.append(f'<a href="#{m[1]}">{m[2]}</a>')
                chunks.append('<section class="lesson-chapter math-unit">'+expanded[m.start():end]+'</section>')
    chunks.append('<section class="lesson-chapter practice" aria-labelledby="practice"><h2 class="chapter" id="practice">练习</h2>'
                  '<ol class="exercise-list"><li>'+quick_exercise+'</li><li>'+exercise+'</li>'+guided_practice+review_practice+'</ol></section>')
    toc.append('<a href="#practice">练习</a>')
    for c in refs:
        # The original slide corpus sometimes repeats the reference heading as
        # its sole subsection. Keep the links and drop that redundant heading.
        c['body']=re.sub(r'^\s*<h3[^>]*>参考(?:资料)?</h3>\s*','',c['body'],count=1)
        if expanded and c is refs[0]:
            label,url=MATH_REFS[ident[0]]
            c['body']+=f'<p>教材体系参考：<a href="{url}">{html.escape(label)}</a>。本讲结合竞赛需求独立编写。</p>'
        chunks.append(emit(c))
    related=RELATED.get(ident, ())
    if related:
        links=''.join(f'<a href="{x}.html">{html.escape(x+" "+titles[x])}</a>' for x in related if x in titles)
        chunks.append('<section class="lesson-chapter related"><h2 class="chapter" id="related">相关知识点</h2><div class="related-links">'+links+'</div></section>')
        toc.append('<a href="#related">相关知识点</a>')

    outline='<nav class="article-toc" aria-label="本讲目录"><strong>本讲目录</strong>'+''.join(toc)+'</nav>'
    article=('<div class="lesson-layout">'+outline+'<article class="reading textbook">'
             '<div class="lead">'+principle+'</div>'+content[:heads[0].start()]+''.join(chunks)+'</article></div>')
    out=intro[:old.start()]+article+intro[old.end():]
    out=out.replace('<main>','<main class="lesson-main">',1)
    out=out.replace('</head>','<script src="../advanced.js" defer></script><script src="../labs.js" defer></script><script src="../math-labs.js" defer></script></head>',1)
    if any(s in out for s in ('<h2>原理</h2>','<h2>实例与推演</h2>','<h2>详细讲解</h2>')):
        raise ValueError(f'{ident}: duplicated introductory headings')
    if out.count(f'data-demo="{ident}"')!=1 or out.count('id="practice"')!=1 or out.count('id="worked-example"')!=1:
        raise ValueError(f'{ident}: missing or duplicate lesson components')
    return out
