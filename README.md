# md2tex-skill

将中文 Markdown 文档（含大量数学公式）通过 Quarto + XeLaTeX 编译为排版精良的 PDF。

## 快速开始

```bash
# 1. 环境检查
bash md2tex-skill/check-env.sh

# 2. 转换 Markdown → Quarto .qmd
python3 md2tex-skill/md2qmd.py 源文件.md tmp/project/template.qmd

# 3. Quarto 渲染 → 生成并修复 .tex → XeLaTeX 三遍编译
cd tmp/project
quarto render template.qmd --to aft-pdf
python3 fix_tex.py        # 注入 CJK 字体、修复章节编号、拆分长公式
xelatex template.tex && xelatex template.tex && xelatex template.tex
```

## 项目结构

```
md2tex-skill/
├── SKILL.md          ← 完整编译流程与故障排查
├── README.md         ← 本文件
├── md2qmd.py         ← .md → .qmd 转换脚本（纯 Python，不用大模型）
└── check-env.sh      ← 环境检查脚本
```

## 关键指标

| 指标 | 目标 |
|------|------|
| 中文字符缺失 | 0 |
| LaTeX 编译错误 | 0 |
| 公式溢出 (Overfull) | ≤5 处，每处 ≤50pt |
| 章节编号重复 | 0 |
| 页码 | 自动生成目录 + 全文 6 章 |

## 依赖

- XeLaTeX (TeX Live)
- Pandoc (≥3.1)
- Quarto (1.4.x) + Deno (1.46.x)
- NotoSansCJKsc-Regular.otf 中文字体
