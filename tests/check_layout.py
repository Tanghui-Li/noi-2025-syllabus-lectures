"""Regression tests for incremental PDF reuse after a source relocation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from layout import lecture_manifest, changed_lectures

old={'1-a.tex':'a','2-b.tex':'b','shared.sty':'c'}
new={'content/tex/1-a.tex':'a','content/tex/2-b.tex':'b','content/tex/shared.sty':'c'}
pdfs={'pdf/1-a.pdf','pdf/2-b.pdf'}
assert changed_lectures(new,old,pdfs)==[]
assert changed_lectures(new,old,{'pdf/2-b.pdf'})==['content/tex/1-a.tex']
assert changed_lectures({**new,'content/tex/2-b.tex':'d'},old,pdfs)==['content/tex/2-b.tex']
assert changed_lectures({**new,'content/tex/3-c.tex':'e'},old,pdfs)==['content/tex/3-c.tex']
assert changed_lectures({**new,'content/tex/shared.sty':'d'},old,pdfs)==['content/tex/1-a.tex','content/tex/2-b.tex']
assert changed_lectures({**new,'site/assets/plot.svg':'new'},old,pdfs)==[]
assert changed_lectures(new,{},pdfs)==['content/tex/1-a.tex','content/tex/2-b.tex']
try:
    lecture_manifest({**new,'1-a.tex':'a'})
except RuntimeError:
    pass
else:
    raise AssertionError('duplicate lecture must be rejected')
print('源目录迁移、PDF 复用、共享资源变化和重复源文件检查通过。')
