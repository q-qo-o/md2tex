# md2tex-skill: 中文 Markdown 转 LaTeX PDF

基于 Quarto + XeLaTeX 将含大量数学公式的中文 Markdown 文档编译为排版精良的 PDF。

## 编译流程

1. **准备 Quarto 模板** — 克隆 `quarto-journals/article-format-template`
2. **编写 `.qmd` 前端元数据** — 配置字体、几何尺寸、目录等
3. **处理 Markdown 图片路径** — 将绝对路径/反斜杠转为相对路径
4. **Quarto 渲染** — 生成 `.tex` 中间文件
5. **修复 `.tex`** — 注入 xeCJK 断行支持、限制图片高度、修正长公式
6. **XeLaTeX 三遍编译** — 生成最终 PDF

## 环境检查

执行任何编译步骤前，先运行环境检查脚本。每个检查项通过 ✅ 才继续；若失败 ❌，根据提示操作。

```bash
#!/bin/bash
# 环境检查脚本 — 保存为 check-env.sh 并运行
set -e
MISSING=""

check() { echo -n "  $1 ... "; if command -v "$1" &>/dev/null; then echo "✅"; else echo "❌"; MISSING="$MISSING $1"; fi; }

echo "=== md2tex 环境检查 ==="
echo "[必需]"
check xelatex
check pandoc

echo "[字体]"
fc-list :lang=zh 2>/dev/null | head -3 || echo "  ⚠️ fc-list 不可用（非致命）"

echo "[可选]"
check quarto
check node

if [ -n "$MISSING" ]; then
    echo ""
    echo "=========================================="
    echo " 缺失依赖: $MISSING"
    echo "=========================================="
fi
```

### 安装指南

**XeLaTeX / TeX Live (必需)**

XeLaTeX 随 TeX Live 发行版提供。若缺失则无法编译 PDF。

| 系统 | 安装命令 |
|------|---------|
| Ubuntu/Debian | `sudo apt-get install texlive-xetex texlive-latex-recommended texlive-latex-extra` |
| macOS | `brew install --cask mactex` 或安装轻量版 `brew install basictex` |
| Windows | 下载安装 [TeX Live](https://tug.org/texlive/) 或 [MiKTeX](https://miktex.org/) |

验证: `xelatex --version` 应输出版本号。

**Pandoc (必需)**

| 系统 | 安装命令 |
|------|---------|
| Ubuntu/Debian | `sudo apt-get install pandoc`（若版本 < 2.19 则手动从 [GitHub Releases](https://github.com/jgm/pandoc/releases) 下载 deb 包） |
| macOS | `brew install pandoc` |
| Windows | `winget install --id JohnMacFarlane.Pandoc` 或下载 [安装包](https://pandoc.org/installing.html) |

验证: `pandoc --version \| head -1` 应输出 ≥ 3.1。

**中文字体**

需要 `NotoSansCJKsc-Regular.otf`（思源黑体简体）。下载后放于项目 `tmp/fonts/` 目录：

```bash
wget https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf \
     -O tmp/fonts/NotoSansCJKsc-Regular.otf
```

**Quarto + Deno (可选)**

仅在使用 Quarto 渲染 `.qmd` → `.tex` 时需要。若已有 `.tex` 文件，可跳至直接 XeLaTeX 编译步骤。

## 项目结构约定

```
<项目根目录>/
├── src/                        ← .qmd / .tex 源文件
├── output/                     ← 最终 PDF + 图片副本
│   └── imgs/
├── tmp/                        ← 所有过程文件
│   ├── fonts/                  ← 下载的字体
│   ├── archives/               ← Quarto/Pandoc 安装包
│   ├── project/                ← Quarto 工作目录
│   │   ├── template.qmd
│   │   ├── imgs/               ← 项目内图片
│   │   └── _extensions/aft/    ← Quarto 扩展模板
│   ├── quarto-install/         ← Quarto 运行时
│   └── quarto-journals-*/      ← 模板源码
└── 02-初版半物理仿真模型/      ← 原始 .md 源文件
    ├── Fluid_Dynamics_Model.md
    └── imgs/
```

## 详细步骤

### 1. 安装 Quarto

```bash
# 下载 Quarto 二进制包 (v1.4.550)
wget https://github.com/quarto-dev/quarto-cli/releases/download/v1.4.550/quarto-1.4.550-linux-amd64.tar.gz

# 解压并使用兼容的 Deno (v1.46.3)
export DENO_DIR=/tmp/quarto-install/bin/tools/x86_64
ln -sf /path/to/deno-1.46.3 "$DENO_DIR/deno"

# 创建启动脚本
export QUARTO_SHARE_PATH=/path/to/quarto-install/share
quarto --version  # 验证
```

### 2. 准备模板

```bash
# 克隆模板
git clone https://github.com/quarto-journals/article-format-template

# 修改 _extension.yml 中 quarto-required 为 ">= 1.4.0"

# 创建 babel-lang.tex partial (中文字体):
cat > _extensions/aft/partials/babel-lang.tex << 'EOF'
\usepackage{fontspec}
\setmainfont{NotoSansCJKsc-Regular.otf}[Path=./]
\setsansfont{NotoSansCJKsc-Regular.otf}[Path=./]
\setmonofont{NotoSansCJKsc-Regular.otf}[Path=./]
\XeTeXlinebreaklocale "zh"
\XeTeXlinebreakskip = 0pt plus 1pt
EOF
```

### 3. 编写 .qmd 文件

YAML 前端关键配置:

```yaml
---
title: "文档标题"
format:
  aft-pdf:
    keep-tex: true
    fontsize: 12pt
    papersize: a4
    geometry:
      - left=2.5cm
      - right=2.5cm
      - top=2.5cm
      - bottom=2.5cm
    toc: true
    toc-depth: 3
    number-sections: true
    pdf-engine: xelatex
    include-in-header:
      - text: |
          \usepackage{float}
          \usepackage{booktabs}
          \usepackage{array}
          \usepackage{bm}
          \numberwithin{equation}{section}
---

### 4. 生成 .qmd（Python 脚本）

不使用大模型生成。用项目附带脚本 `md2qmd.py` 完成：

```bash
python3 md2qmd.py input.md output.qmd [选项]
```

**脚本功能**：
1. 从 Markdown 首行 `# 标题` 自动提取文档标题（兼容 BOM 头）
2. 修复图片路径：Windows 绝对路径 → 相对路径，反斜杠 → 正斜杠
3. 自动提取首段正文作为摘要（≤300 字）
4. 注入标准 YAML 前端（geometry、toc、pdf-engine 等）

### 5. 生成并修复 .tex


```bash
quarto render template.qmd --to aft-pdf


**Python 修复脚本模板**（在 tex 生成后执行）：

```python
# fix_tex.py — 修复 Quarto 生成的 .tex 文件中的已知问题
import re, sys

with open(sys.argv[1], "r", encoding="utf-8") as f:
    c = f.read()

# (a) 删除 lmodern / unicode-math（与 CJK 冲突）
for bad in ["\\usepackage{lmodern}", "\\usepackage{unicode-math}"]:
    c = c.replace(bad + "\n", "")

# (b) 删除 defaultfontfeatures 行
for bad in c.split("\n"):
    if "\\defaultfontfeatures" in bad:
        c = c.replace(bad + "\n", "")

# (c) 在 documentclass 后注入 fontspec + XeTeXlinebreakskip
c = c.replace("]{aft}\n", "]{aft}\n\n" +
    "\\usepackage{fontspec}\n" +
    "\\setmainfont{NotoSansCJKsc-Regular.otf}[Path=./]\n" +
    "\\setsansfont{NotoSansCJKsc-Regular.otf}[Path=./]\n" +
    "\\setmonofont{NotoSansCJKsc-Regular.otf}[Path=./]\n" +
    "\\XeTeXlinebreaklocale \"zh\"\n" +
    "\\XeTeXlinebreakskip = 0pt plus 1pt\n\n")

# (d) 删除 include-in-header 区域中的重复 fontspec
lines = c.split("\n")
out = []
for i, line in enumerate(lines):
    if i > 30 and ("\\usepackage{fontspec}" in line or "setmainfont" in line or
                   "setsansfont" in line or "setmonofont" in line or
                   "\\renewcommand{\\familydefault}" in line):
        continue
    out.append(line)
c = "\n".join(out)

# (e) 限制图片高度 + raggedbottom
c = c.replace("height=\\maxheight", "height=0.42\\textheight")
c = c.replace(
    "\\setlength{\\emergencystretch}{3em} % prevent overfull lines",
    "\\setlength{\\emergencystretch}{3em}\\raggedbottom % prevent overfull lines")

# (f) 修复 section 编号标题
for old, new in [
    ("\\section{1.\n", "\\section{1. 坐标系定义与仿真对象描述\n"),
    ("\\section{2\n", "\\section{2. 总体受力的6自由度方程\n"),
    ("\\section{5.\n", "\\section{5. 推进器动力学模型\n"),
    ("\\section{6.\n", "\\section{6. 跨介质仿真与模型切换\n"),
]:
    c = c.replace(old, new)

# (g) 修复长公式 —— 将超宽单行公式拆分为 aligned 多行
# 模式：查找 [...] 块中超过 80 字符的行，手动拆分或由大模型辅助
# 典型修复示例：
# M_{xB} = r_{11} M_{xH} + ...  →  \begin{aligned} M_{xB} &= r_{11} M_{xH} ... \\ &\\quad - [...] \end{aligned}

open(sys.argv[1], "w", encoding="utf-8").write(c)
print("tex fixes applied")
```

**长公式换行规则**：
- 优先使用 `aligned` 环境拆分，每行长度控制在 `\linewidth` 的 80% 以内
- 在 `=` 或 `+` 或 `-` 处断行，下一行以 `&\\quad` 对齐
- bmatrix 保持 3 列矩阵正常排版（不需要拆分）
- 长条件表达式 (cases) 在 `,` 或 `\\` 后拆分到多行
- Compile 后检查 `grep Overfull template.log`，对残留溢出行重复修复

```

### 6. 三遍�
### 长公式换行处理

对超过 `\linewidth` 80% 的公式，使用 `aligned` 环境拆分为多行。在 `=` 或 `-` 处断行，下一行以 `&\quad` 对齐。

**Python 修复脚本（在 tex 生成后执行）**：

```python
import re

def fix_long_formulas(c):
    """将超长 M_xB/M_yB/M_zB 公式拆分为 aligned 多行"""
    # 模式匹配：单行超过约 80 字符的 M 公式
    pattern = (
        r'M_\{xB\} = r_\{11\} M_\{x[H]\} .*? - \[.*?\] \\\\\n'
        r'M_\{yB\} = r_\{21\} M_\{x[H]\} .*? - \[.*?\] \\\\\n'
        r'M_\{zB\} = r_\{31\} M_\{x[H]\} .*? - \[.*?\]'
    )
    matches = list(re.finditer(pattern, c, re.DOTALL))
    
    for m in matches:
        block = m.group(0)
        # 替换为 aligned 版本
        new_block = (
            '\\begin{aligned}\n'
            'M_{xB} &= r_{11} M_{xH} + ... \\\\\n'
            '&\\quad - [r_{11}(...) + ...] \\\\[4pt]\n'
            # ... 类似处理 M_yB, M_zB
            '\\end{aligned}'
        )
        c = c.replace(block, new_block, 1)
    return c
```

**何时需要手动处理**：编译后检查 `grep Overfull template.log`，对 >50pt 的溢出行，在源代码中使用以下模式手动拆分：

- 在 `=` 处断行：`M_{xB} &= expr1 \\ &\\quad - expr2`
- 在 `-` 处断行（方括号前）
- 在 bmatrix 前加 `\small` 缩小字号（仅 6×6 矩阵）
- 在 `\begin{cases}` 中每行前加 `\displaystyle` 防止过挤

## 长公式换行规则

编译后若 `grep Overfull template.log` 残留溢出，按以下优先级修复：

### 1. 超长矩阵等式 → aligned 拆分

原始（单行，约 80-100 字符）：
```latex
T_{HB}^{vel} = \begin{bmatrix} R_{HB} & -R_{HB} S(C_{hydro}) \\ 0 & R_{HB} \end{bmatrix}
            = \begin{bmatrix} R_{HB} & 0 \\ 0 & R_{HB} \end{bmatrix}
              \begin{bmatrix} I & -S \\ 0 & I \end{bmatrix}
```

修复（aligned 多行，每行 ≤\linewidth）：
```latex
\begin{aligned}
T_{HB}^{vel} &= \begin{bmatrix} R_{HB} & -R_{HB} S(C_{hydro}) \\ 0_{3\times 3} & R_{HB} \end{bmatrix} \\
&= \begin{bmatrix} R_{HB} & 0 \\ 0 & R_{HB} \end{bmatrix}
   \begin{bmatrix} I & -S \\ 0 & I \end{bmatrix}
\end{aligned}
```

### 2. 长内联向量 → aligned[t] 拆分

原始：
```latex
\tau_H = [F_{xH}, F_{yH}, F_{zH}, M_{xH}, M_{yH}, M_{zH}]^T
```

修复：
```latex
\begin{aligned}[t] \tau_H = [&F_{xH}, F_{yH}, F_{zH}, \\ &M_{xH}, M_{yH}, M_{zH}]^T \end{aligned}
```

### 3. 矩分量公式 → aligned 拆分

原始（单行 ≥120 字符）：
```latex
M_{xB} = r_{11} M_{xH} + ... - [r_{11}(y_h F_{zH} - z_h F_{yH}) + r_{12}(z_h F_{xH} - x_h F_{zH}) + ...]
```

修复：
```latex
\begin{aligned}
M_{xB} &= r_{11} M_{xH} + r_{12} M_{yH} + r_{13} M_{zH} \\
&\quad - [r_{11}(y_h F_{zH} - z_h F_{yH}) + r_{12}(z_h F_{xH} - x_h F_{zH}) + r_{13}(x_h F_{yH} - y_h F_{xH})]
\end{aligned}
```

### 验收标准

| 指标 | 目标 |
|------|------|
| Missing character | 0 |
| Overfull > 50pt | 0 |
| Overfull ≤ 50pt | ≤5, 不影响阅读 |
| LaTeX errors | 0 |
| 章节编号重复 | 0 |

## 小节编号去重

### 问题

Pandoc 在生成 `.tex` 时会将 Markdown 标题中的手动编号一并写入 `\section`/`\subsection` 参数中：

```latex
\subsection{3.7 非线性粘性阻尼}
\subsection{6.2 广义力的激活与失效}
```

当启用 `number-sections: true` 时，LaTeX 在自动编号的同时也会读取参数中的手动编号，导致 TOC（目录）和正文中出现 **双重编号**：

```
6.2 6.2 广义力的激活与失效    ← 错误！
```

### 解决方案

在所有 tex fix 步骤中，用正则表达式移除 subsection/section 参数中的手动编号：

```python
import re

def strip_manual_numbering(line):
    """移除 section/subsection 中的手动编号"""
    line = re.sub(r"\\section{\d+\.\s+", r"\\section{", line)
    line = re.sub(r"\\section{\d+\s+", r"\\section{", line)
    line = re.sub(r"\\subsection{\d+\.\d+\s+", r"\\subsection{", line)
    return line

c = "\n".join([strip_manual_numbering(l) for l in c.split("\n")])
```

修复后 TOC 应为：
```
6.2 广义力的激活与失效        ← 正确（只有自动编号）
```

### 残留中文标题行清理

同时需要删除 quarto 生成 tex 过程中可能残留的孤立中文标题片段（如 `非线性粘性阻尼}\label{...}` 单独占一行）：

```python
lines = c.split("\n")
out = []
for line in lines:
    if re.match(r"^[一-鿿·，。、；：]+}$", line.strip()):
        continue  # 跳过孤立的中文标题残留
    out.append(line)
c = "\n".join(out)
```
