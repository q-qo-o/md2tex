#!/usr/bin/env python3
"""md2qmd.py — 将中文 Markdown 文件转换为 Quarto .qmd 文件

用法:
    python3 md2qmd.py <输入.md> [输出.qmd] [选项]

选项:
    --title TITLE       文档标题 (默认从 md 第一行 # 提取)
    --subtitle SUBTITLE 副标题
    --author AUTHOR     作者 (默认 "仿真团队")
    --imgs-dir DIR      图片目录 (默认 "imgs")
    --font FONT         中文字体 (默认 "NotoSansCJKsc-Regular.otf")
"""

import re, sys, os, argparse

# ============================================================
# QMD YAML 前端模板
# ============================================================
QMD_FRONTMATTER = """---
title: "{title}"
{subtitle_line}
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
          \\usepackage{{float}}
          \\usepackage{{booktabs}}
          \\usepackage{{array}}
          \\usepackage{{bm}}
          \\numberwithin{{equation}}{{section}}
author:
  - name: {author}
abstract: |
  {abstract_line}
keywords: [流体力学, 半物理仿真, 6自由度]
reference-section-title: 参考文献
---
"""


def extract_abstract(body: str) -> str:
    """从正文摘要（第一节第一段）提取摘要"""
    # 移除 # 标题行和 ## 小节标题，取第一段非空文本
    lines = body.split('\n')
    text_lines = []
    in_heading = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#') or stripped.startswith('---') or stripped.startswith('!['):
            continue
        if not stripped:
            if text_lines:
                break
            continue
        # 跳过纯数学公式行
        if stripped.startswith('$$') or stripped.startswith('$'):
            continue
        text_lines.append(stripped)
        if len(' '.join(text_lines)) > 200:
            break

    abstract = ' '.join(text_lines)[:300]
    if len(abstract) == 300:
        abstract += '...'
    return abstract


def fix_image_paths(body: str, imgs_dir: str) -> str:
    """修复图片路径：Windows 绝对路径 → 相对路径，反斜杠 → 正斜杠"""
    # 处理 Windows 绝对路径: ![](C:\Users\...\imgs\xx.png)
    body = re.sub(
        r'!\[([^\]]*)\]\([A-Za-z]:\\.*?imgs\\(.+?)\)',
        lambda m: f'![{m.group(1)}]({imgs_dir}/{m.group(2)})',
        body
    )
    # 处理相对路径中的反斜杠: .\imgs\xx.png → imgs/xx.png
    body = re.sub(
        r'!\[([^\]]*)\]\(\.\\imgs\\(.+?)\)',
        lambda m: f'![{m.group(1)}]({imgs_dir}/{m.group(2)})',
        body
    )
    # 仅修复图片路径中的反斜杠 → 正斜杠
    # 不破坏 LaTeX 数学公式中的 \\ (换行符) 和 \ (转义符)
    # 保持 \\ 和 \ 不变, 只修复 Windows 路径
    body = re.sub(
        r'!\[([^\]]*)\]\(([^)]+)\)',
        lambda m: f'![{m.group(1)}]({m.group(2).replace(chr(92), "/")})',
        body
    )
    return body


def convert_md_to_qmd(md_path: str, qmd_path: str, **opts) -> str:
    """主转换函数"""
    # 读取 Markdown 源文件
    with open(md_path, 'r', encoding='utf-8-sig') as f:
        content = f.read()

    lines = content.split('\n')

    # 提取标题（第一行 # ...），跳过 BOM
    title = opts.get('title', '')
    body_start = 0
    if lines and (lines[0].lstrip('﻿').startswith('# ') or lines[0].startswith('# ')):
        clean_line = lines[0].lstrip('﻿')
        if not title and clean_line.startswith('# '):
            title = clean_line[2:].strip()
        body_start = 1
    elif not title:
        title = '未命名文档'

    # 正文
    body = '\n'.join(lines[body_start:])

    # 修复图片路径
    body = fix_image_paths(body, opts.get('imgs_dir', 'imgs'))

    # 提取摘要
    abstract = opts.get('abstract', extract_abstract(body))
    if not abstract:
        abstract = '本文档描述了相关模型的理论基础与数学推导。'

    # 构建副标题行
    subtitle = opts.get('subtitle', '')
    subtitle_line = f'subtitle: "{subtitle}"' if subtitle else ''

    # 组装 YAML 前端
    author = opts.get('author', '仿真团队')
    frontmatter = QMD_FRONTMATTER.format(
        title=title,
        subtitle_line=subtitle_line,
        author=author,
        abstract_line=abstract
    )

    # 组装完整输出
    output = frontmatter + body

    # 写入
    if qmd_path:
        os.makedirs(os.path.dirname(qmd_path) or '.', exist_ok=True)
        with open(qmd_path, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f'✓ 已生成: {qmd_path} ({len(output)} 字符)')

    return output


def main():
    parser = argparse.ArgumentParser(description='将中文 Markdown 转换为 Quarto .qmd 文件')
    parser.add_argument('input', help='输入 Markdown 文件')
    parser.add_argument('output', nargs='?', help='输出 .qmd 文件')
    parser.add_argument('--title', help='文档标题', default='')
    parser.add_argument('--subtitle', help='副标题', default='')
    parser.add_argument('--author', help='作者', default='')
    parser.add_argument('--imgs-dir', help='图片目录', default='imgs')
    parser.add_argument('--abstract', help='摘要', default='')
    args = parser.parse_args()
    out = args.output or os.path.splitext(args.input)[0] + '.qmd'
    convert_md_to_qmd(args.input, out, title=args.title, subtitle=args.subtitle,
                      author=args.author, imgs_dir=args.imgs_dir, abstract=args.abstract)

if __name__ == '__main__':
    main()
