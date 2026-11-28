# Royce's blog

Markdown 源文件放在 `blog/`，Python 生成器放在 `generator/`。本地和 GitHub Actions 都执行同一个构建命令。

## 本地构建

安装 [uv](https://docs.astral.sh/uv/) 后，在仓库根目录运行：

```sh
make build     # 生成 blog/_build/
make serve     # 本地预览 http://127.0.0.1:5001/
```

预览服务会在内容、模板或 Python 文件变动后重新构建。刷新浏览器即可看到结果。构建使用 `uv.lock` 锁定的依赖。

## 写文章

新建 `blog/posts/2026/11-28-hello.md`。文件路径决定发布日期和网址 `/2026/11/28/hello/`，第一个一级标题作为文章标题。

```markdown
---
draft: true
summary: "一句话介绍这篇文章。"
---

# Hello

从这里开始写正文。
```

删除 `draft: true` 后，文章会出现在首页和归档中。每次构建都会重新生成整个发布目录，已撤回文章的旧链接和 Markdown 副本也会被移除。草稿标记仅作用于站点生成；提交到公开 Git 仓库的源文件仍可被读取。

## 改页面和生成器

| 要做的事 | 文件 |
| --- | --- |
| 编辑独立页面 | `blog/about.md`、`blog/projects.md`。同级添加 `notes.md` 即可生成 `/notes/`。 |
| 引用图片或附件 | 把文件放进 `blog/static/`，在 Markdown 中引用 `/static/文件名`。 |
| 调整站名和每页文章数 | `generator/config.py` |
| 修改导航和页面模板 | `generator/templates/layout.html`、`generator/templates/blog/` |
| 改变 Markdown 渲染 | `generator/markup.py` |
| 修改扫描、网址和输出规则 | 从 `generator/builder.py` 的 `Builder.build()` 读起。分页逻辑在 `generator/pagination.py`。 |

## 发布

推送到 `main` 后，GitHub Actions 构建并将 `blog/_build/` 部署到 [dfyuu.github.io](https://dfyuu.github.io/)。指向 `main` 的拉取请求只运行检查和构建。首次启用时，在仓库 Settings → Pages → Source 选择 GitHub Actions。工作流定义在 [deploy.yml](.github/workflows/deploy.yml)。

本项目的目录和写作流程参考了 [lucumr](https://github.com/mitsuhiko/lucumr)。生成器使用 Marko、Pygments、PyYAML 和 Jinja。
