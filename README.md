# NOI大纲（2025版）讲稿与在线教材

依据《全国青少年信息学奥林匹克系列竞赛大纲（2025年修订版）》组织，面向信息学竞赛学习者与教师。

**[在线阅读完整教材](https://tanghui-li.github.io/noi-2025-syllabus-lectures/)** · [PDF 讲稿目录](https://github.com/Tanghui-Li/noi-2025-syllabus-lectures/tree/gh-pages/pdf)

| 级别 | 知识点数 |
| --- | ---: |
| 入门级 | 116 |
| 提高级 | 94 |
| NOI 级 | 67 |
| 合计 | 277 |

课程网站按大纲顺序提供可检索的目录。点击知识点名称阅读 HTML，另有 PDF 入口。网页教材包含理论、推导、算例、代码、术语解释、交互演示与练习解析。初、高中代数和几何分别参考人教版初中数学及高中数学 B 版的知识体系独立编写。编号为项目内部索引。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| 根目录编号开头的 .tex | 277 份 Beamer 讲稿源文件 |
| index.html | 全部课程的唯一目录 |
| web/lessons/ | 各课的导入、基础示例与随堂练习源片段 |
| web/guided.json | 全部 277 讲的导学、推演与提示练习 |
| web/review.json | 进一步应用、证明及练习 |
| web/supplements/ | 每讲的专题例题与练习 |
| web/deeper.json | 深入专题讲解 |
| web/math/ | 初高中数学四讲的长篇教材 |
| web/glossary.json | 共用术语库 |
| web/programs/ | 完整 C++17 示例与测试数据 |
| web/*.js、web/course.css | 交互演示与页面样式 |
| scripts/ | 生成、校验、增量编译及发布工具 |

main 保存教材源文件。gh-pages 保存生成后的 HTML、PDF、TeX、可下载代码、图示及构建报告；不重复发布中间教学数据。离线使用可下载 gh-pages 分支 ZIP，解压后打开 index.html。main 中的课程导入文件是构建输入，完整课程请访问在线教材。

## 构建与校验

GitHub Actions 自动执行数据预检、C++ 示例编译与对拍、脚本检查、网页生成、站内链接检查及发布。修改 HTML 内容无需重新编译未改动的 PDF。构建使用 Python 3、Pandoc、Poppler 工具，编译 PDF 另需 XeLaTeX 及中文字体。PDF 文本核对报告区分已比较、低覆盖、无法提取可比较文本的页面；源 frame 对应检查独立进行。

欢迎报告知识错误及提出改进建议，详见 [参与贡献](CONTRIBUTING.md) 和 [版本记录](CHANGELOG.md)。
