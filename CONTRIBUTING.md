# 参与贡献

请在 Issues 中注明课程编号、具体段落或 PDF 页码，附反例、推导或参考来源。

## 修改位置

- 导学、推演和提示练习：`content/html/data/guided.json`。
- 拓展应用、证明与练习：`content/html/data/review.json`。
- 深入专题、术语：`content/html/data/deeper.json`、`glossary.json`。
- 例题及数学长文：`content/html/supplements/`、`content/html/math/`。
- 基础原理、基础案例和随堂练习：`content/html/data/basics.json`。
- C++ 示例和样例数据：`content/html/programs/`，同步检查 `tests/web_program_oracles.py`。
- PDF 讲稿：`content/tex/` 中相应编号的 TeX，保留文件名。
- 网站目录数据：`site/catalogue.json`；页面模板与浏览器资源：`site/templates/`、`site/assets/`。

新术语应在首次使用处解释，通用定义集中维护。HTML 可独立于 PDF 更新。

## 测试

在仓库根目录执行：

```bash
python3 tests/check_layout.py
python3 tests/check_web_data.py
python3 tests/check_web_programs.py
for file in site/assets/*.js; do node --check "$file"; done
node tests/check_math_labs.js
python3 tests/check_web_structure.py --self-test
```

完整构建与发布由 GitHub Actions 执行。需要本地构建时，先提交修改并保持 Git 工作区干净，在已连接 origin 的 Git 仓库根目录运行 `python3 scripts/publish.py prepare`，安装所需依赖后运行 `python3 scripts/publish.py build`，再执行 `python3 tests/check_web_structure.py build/site` 与 `python3 tests/check_site_files.py build/site`。生成站点位于 `build/site/`。不要提交生成产物，也不要直接编辑 gh-pages。
