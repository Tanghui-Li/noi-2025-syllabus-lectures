# 参与贡献

欢迎通过 Issues 报告定义、推导、算法、代码、习题和网页问题。请注明课程编号、具体段落或 PDF 页码，有条件时附上反例、推导或可靠来源。

HTML 为主要在线教材。修改导学和推演请编辑 web/guided.json；拓展应用及练习编辑 web/review.json；专题例题编辑 web/supplements/ 中相应编号文件；数学长篇教材编辑 web/math/。新术语应在首次使用处解释，通用定义集中维护在 web/glossary.json。源片段 web/lessons/ 保留导入和随堂练习。

PDF 讲稿修改对应 TeX 文件，保留编号和文件名；HTML 内容改进可单独提交。完整示例程序存放在 web/programs/，更新时同步样例和对拍规则。

提交前可运行：

~~~bash
python3 scripts/check_web_data.py
python3 scripts/check_web_programs.py
node --check web/course.js
node --check web/advanced.js
node --check web/labs.js
node scripts/check_math_labs.js
python3 scripts/check_web_structure.py --self-test
~~~

完整构建由 GitHub Actions 完成。课程目录仅维护根目录 index.html，新增或改名时同步对应源文件。不要提交 build/、pdf/ 或生成后的完整 HTML 到 main。
