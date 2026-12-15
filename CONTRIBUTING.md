# 参与贡献

欢迎通过 GitHub Issues 报告讲稿中的定义、数学推导、算法、代码、例题和排版问题。请注明讲稿编号、页码和具体问题，有条件时附上反例、正确推导或参考资料。

提交 Pull Request 时，请直接修改对应的 TeX 源文件，保留现有文件名和 Berlin 版式。修改涉及的知识点、原因及参考来源可写在 PR 描述中。只提交 TeX 修改，PDF 由合并到 main 后的 GitHub Actions 自动更新。若知识点名称或文件名发生变化，请同步更新根目录 `index.html` 与 README 中的课程条目。

本地编译单份讲稿：

```bash
mkdir -p pdf
xelatex -interaction=nonstopmode -halt-on-error -output-directory=pdf "文件名.tex"
xelatex -interaction=nonstopmode -halt-on-error -output-directory=pdf "文件名.tex"
```
