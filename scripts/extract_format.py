#!/usr/bin/env python3
"""
world-doc-importer 文件格式提取工具
支持 PDF、DOCX、EPUB，将全文提取为纯文本输出
用法: python3 extract_format.py <filepath> [--preview N]
"""

import sys
import os
import argparse


def extract_pdf(filepath):
    try:
        import pypdf
        reader = pypdf.PdfReader(filepath)
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages.append(f"\n--- 第{i+1}页 ---\n{text}")
        return '\n'.join(pages)
    except ImportError:
        pass

    # 降级：pdftotext 命令
    import subprocess
    result = subprocess.run(['pdftotext', filepath, '-'], capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout
    raise RuntimeError("无法读取 PDF。请安装 pypdf（pip install pypdf）或 pdftotext")


def extract_docx(filepath):
    try:
        from docx import Document
        doc = Document(filepath)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return '\n\n'.join(paragraphs)
    except ImportError:
        raise RuntimeError("无法读取 DOCX。请安装 python-docx（pip install python-docx）")


def extract_epub(filepath):
    try:
        import zipfile
        from xml.etree import ElementTree as ET

        texts = []
        with zipfile.ZipFile(filepath, 'r') as z:
            # 读取 OPF 找到阅读顺序
            opf_files = [f for f in z.namelist() if f.endswith('.opf')]
            spine_items = []

            if opf_files:
                opf_content = z.read(opf_files[0]).decode('utf-8', errors='replace')
                root = ET.fromstring(opf_content)
                ns = {'opf': 'http://www.idpf.org/2007/opf'}

                # 获取 spine 顺序
                manifest = {}
                for item in root.findall('.//opf:item', ns):
                    manifest[item.get('id')] = item.get('href')

                for itemref in root.findall('.//opf:itemref', ns):
                    idref = itemref.get('idref')
                    if idref in manifest:
                        spine_items.append(manifest[idref])

            if not spine_items:
                spine_items = [f for f in z.namelist() if f.endswith(('.html', '.xhtml', '.htm'))]

            opf_dir = os.path.dirname(opf_files[0]) if opf_files else ''

            for item_href in spine_items:
                full_path = os.path.join(opf_dir, item_href).lstrip('/')
                candidates = [full_path, item_href]
                for path in candidates:
                    if path in z.namelist():
                        content = z.read(path).decode('utf-8', errors='replace')
                        # 去除 HTML 标签
                        text = ET.tostring(
                            ET.fromstring(f'<root>{content}</root>'),
                            encoding='unicode', method='text'
                        ) if False else content
                        # 简单正则去 HTML
                        import re
                        text = re.sub(r'<[^>]+>', '', content)
                        text = re.sub(r'&nbsp;', ' ', text)
                        text = re.sub(r'&lt;', '<', text)
                        text = re.sub(r'&gt;', '>', text)
                        text = re.sub(r'&amp;', '&', text)
                        text = re.sub(r'\n{3,}', '\n\n', text)
                        texts.append(text.strip())
                        break

        return '\n\n'.join(texts)
    except Exception as e:
        raise RuntimeError(f"无法读取 EPUB：{e}")


def extract_txt(filepath):
    encodings = ['utf-8', 'gbk', 'gb2312', 'big5', 'utf-16']
    for enc in encodings:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, LookupError):
            continue
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        return f.read()


def main():
    parser = argparse.ArgumentParser(description='文档格式提取工具')
    parser.add_argument('filepath', help='输入文件路径')
    parser.add_argument('--preview', type=int, default=0, help='只输出前N个字符（0表示全部）')
    parser.add_argument('--stats', action='store_true', help='只输出统计信息')
    args = parser.parse_args()

    ext = os.path.splitext(args.filepath)[1].lower()

    extractors = {
        '.pdf': extract_pdf,
        '.docx': extract_docx,
        '.doc': extract_docx,
        '.epub': extract_epub,
        '.txt': extract_txt,
        '.md': extract_txt,
    }

    if ext not in extractors:
        print(f"不支持的格式：{ext}（支持：{', '.join(extractors.keys())}）", file=sys.stderr)
        sys.exit(1)

    text = extractors[ext](args.filepath)

    if args.stats:
        lines = text.count('\n')
        chars = len(text)
        print(f"字符数: {chars:,}")
        print(f"行数: {lines:,}")
        print(f"预估字数（中文）: {chars:,}")
        print(f"建议分块数（每块20000字）: {max(1, chars // 20000)}")
        return

    if args.preview > 0:
        print(text[:args.preview])
    else:
        print(text)


if __name__ == '__main__':
    main()
