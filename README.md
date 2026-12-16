## 《王孟源文集》修订说明 

Google Drive 下载地址：https://drive.google.com/drive/folders/1eLq7tAwzfFbfsQbgb4nA7WzRbaSCLOxR

欢迎读者提供意见或者建议，最重要的是反馈内容缺失、格式错误的信息。反馈渠道：
1. 提 issue (https://github.com/taizihuang/wmybook/issues)
2. Google Drive 中的《勘误说明》

## 构建

依赖 Python 3.10+、`pandas`、`beautifulsoup4`、`lxml`；生成 PDF 还需要 XeLaTeX（含 `ctex` 与 `pdfpages`）与中文字体，生成 EPUB 还需要 Pandoc。

```bash
pip install -r requirements.txt
python -m wmybook                      # 生成《文集》和《访谈》的 PDF、EPUB
python -m wmybook articles             # 只生成《文集》
python -m wmybook transcripts --target epub
python -m wmybook articles --target tex --out-dir build  # 只写出 TeX 源文件
python -m wmybook --target index       # 生成仓库根目录的 index.html 统计页
```

`--target` 可取 `pdf`、`epub`、`tex`、`index`，可同时指定多个；`--version` 可覆盖 `version` 文件中的版本号。TeX、PDF、EPUB 和统计页默认输出到仓库根目录。PDF 和 EPUB 会使用 `covers/` 下对应的封面（文集为 `truth-and-logic_essays.*`，访谈为 `truth-and-logic_interviews.*`）。

代码结构：

- `wmybook/corpus.py`：读取 `article.json`、`annotation.json`、留言 pickle 和 errata，整理为 `Article`、`Comment` 数据。
- 文章标题与正文使用 JSON 中的原始繁体版本；同一篇文章的后注按 `后注N` 编号顺序拼接到正文末尾，留言和回复仍来自 `comment.pkl`。
- `wmybook/markup.py`：HTML 到 LaTeX 的转换规则。
- `wmybook/articles.py`：文集（文章与问答）渲染。
- `wmybook/transcripts.py`：访谈解析与渲染。
- `wmybook/site.py`、`wmybook/templates/index.html`：年度统计页（文章、后注、访谈、留言与回复）的数据汇总与静态页面模板。
- `wmybook/build.py`、`wmybook/cli.py`：TeX 生成、XeLaTeX/Pandoc 调用与命令行入口。
- `tests/`：转换规则和渲染逻辑的回归测试，运行 `python -m unittest discover -s tests`。

### v0.4.0

内容改动：
- 《文集》更新到 2026-12
- 《访谈》更新到 2026-12

### v0.3.0

内容改动：
- 《文集》更新到 2025-12-24
- 《访谈》更新到 2025-12-19
- 添加 epub 格式

### v0.2.0

内容改动：
- 《文集》更新到 2024-12-21
- 《访谈》更新到 2024-11-15

### v0.1.0

略