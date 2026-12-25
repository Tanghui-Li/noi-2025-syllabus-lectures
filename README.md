# NOI大纲（2025版）讲稿与在线教材

依据《全国青少年信息学奥林匹克系列竞赛大纲（2025年修订版）》组织，面向信息学竞赛学习者与教师。

**[在线阅读完整教材](https://tanghui-li.github.io/noi-2025-syllabus-lectures/)** · [PDF 讲稿目录](https://github.com/Tanghui-Li/noi-2025-syllabus-lectures/tree/gh-pages/pdf) · [TeX 讲稿源文件](https://github.com/Tanghui-Li/noi-2025-syllabus-lectures/tree/main/content/tex)

| 级别 | 知识点数 |
| --- | ---: |
| 入门级 | 116 |
| 提高级 | 94 |
| NOI 级 | 67 |
| 合计 | 277 |

## 分支

- `main`：唯一的教材与代码维护分支。所有源文件、网页资源、测试和构建工具在此维护。
- `gh-pages`：GitHub Actions 自动生成的发布快照，含完整 HTML、PDF、图示、下载代码和核验报告。请勿直接修改。离线阅读可下载该分支 ZIP，解压后打开 index.html。

## 源码目录（main）

```text
content/
  tex/                    277 份 Beamer 讲稿
  html/
    supplements/          各讲专题例题与练习
    math/                 初高中数学四讲长篇教材
    data/                 基础讲解、导学、拓展、深度专题及共用术语 JSON
    programs/             C++ 示例和样例数据
site/
  catalogue.json          唯一课程目录数据（编号、标题、难度、源文件）
  templates/              首页与课程 HTML 模板
  assets/                 浏览器 CSS / JavaScript
  .nojekyll
scripts/                  构建、转换、路径管理和发布
tests/                    数据、结构、程序和数学实验测试
.github/workflows/        自动构建和部署
```

`content/html/data/basics.json` 保存每讲的基础原理、例子及练习答案。所有课程使用 `site/templates/lesson.html`，首页和课程导航由 `site/catalogue.json` 生成，完整 HTML 在构建时结合 TeX、导学、专题例题、数学长文和术语数据生成。源目录与公开 URL 独立；既有 `web/lessons/<编号>.html` 和 `pdf/<讲稿>.pdf` 地址保持不变。

## 构建

GitHub Actions 执行预检、C++ 编译与对拍、JavaScript 检查、PDF 增量编译、HTML 生成、链接核验及发布。PDF 按 TeX blob 内容及共享资源变化判断是否重编译，单纯移动目录不触发全量编译。依赖 Python 3、Node.js、G++、Pandoc、Poppler；编译 PDF 另需 XeLaTeX 和中文字体。

详见 [参与贡献](CONTRIBUTING.md) 和 [版本记录](CHANGELOG.md)。
