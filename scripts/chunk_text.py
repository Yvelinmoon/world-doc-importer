#!/usr/bin/env python3
"""
world-doc-importer 分块脚本
将超长文本按章节/段落边界切分为可处理的块
用法: python3 chunk_text.py <filepath> [--chunk-size 20000] [--list-only]
"""

import sys
import re
import json
import argparse

CHAPTER_PATTERNS = [
    # 中文章节
    r'\n第[零一二三四五六七八九十百千\d]+[章节回卷篇][^\n]{0,20}\n',
    r'\n[卷篇][零一二三四五六七八九十百千\d]+[^\n]{0,20}\n',
    # 英文章节
    r'\nChapter\s+\d+[^\n]{0,50}\n',
    r'\nPart\s+[IVX\d]+[^\n]{0,50}\n',
    # 数字标题
    r'\n\d{1,3}[\.、]\s+[^\n]{2,50}\n',
    # 分隔线
    r'\n[=\-]{4,}\n',
    r'\n\*{3,}\n',
    # 双换行（段落）
    r'\n\n',
]


def find_chapter_boundaries(text):
    """查找所有章节边界位置"""
    boundaries = {0}
    for pat in CHAPTER_PATTERNS[:6]:  # 前6个为强边界
        for m in re.finditer(pat, text):
            boundaries.add(m.start())
    return sorted(boundaries)


def chunk_text(filepath, target_size=20000):
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        text = f.read()

    total_len = len(text)
    boundaries = find_chapter_boundaries(text)

    chunks = []
    current_start = 0

    while current_start < total_len:
        # 理想结束位置
        ideal_end = min(current_start + target_size, total_len)

        if ideal_end >= total_len:
            chunks.append({
                'index': len(chunks) + 1,
                'start': current_start,
                'end': total_len,
                'length': total_len - current_start,
                'preview': text[current_start:current_start + 150].replace('\n', ' ').strip()
            })
            break

        # 在目标区间内寻找最近的强边界
        min_end = current_start + int(target_size * 0.5)
        max_end = current_start + int(target_size * 1.5)
        candidate_boundaries = [b for b in boundaries if min_end <= b <= max_end]

        if candidate_boundaries:
            end = min(candidate_boundaries, key=lambda b: abs(b - ideal_end))
        else:
            # 退而求其次：在 ideal_end 附近找段落边界
            search_start = max(current_start, ideal_end - 500)
            para_match = None
            for m in re.finditer(r'\n\n', text[search_start:ideal_end + 200]):
                para_match = m
            if para_match:
                end = search_start + para_match.end()
            else:
                end = ideal_end

        chunks.append({
            'index': len(chunks) + 1,
            'start': current_start,
            'end': end,
            'length': end - current_start,
            'preview': text[current_start:current_start + 150].replace('\n', ' ').strip()
        })
        current_start = end

    return chunks, total_len, text


def extract_chunk(filepath, start, end):
    """提取指定范围的文本"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        text = f.read()
    return text[start:end]


def main():
    parser = argparse.ArgumentParser(description='文本分块工具')
    parser.add_argument('filepath', help='输入文件路径')
    parser.add_argument('--chunk-size', type=int, default=20000, help='目标块大小（字符数）')
    parser.add_argument('--list-only', action='store_true', help='只列出分块信息，不输出内容')
    parser.add_argument('--extract', type=int, help='提取第N块的内容（从1开始）')
    parser.add_argument('--json', action='store_true', help='以JSON格式输出块列表')
    args = parser.parse_args()

    chunks, total_len, text = chunk_text(args.filepath, args.chunk_size)

    if args.json:
        print(json.dumps({
            'total_length': total_len,
            'total_chunks': len(chunks),
            'chunks': [{k: v for k, v in c.items() if k != 'preview'} for c in chunks]
        }, ensure_ascii=False, indent=2))
        return

    print(f"文件路径: {args.filepath}")
    print(f"总长度: {total_len:,} 字符")
    print(f"分为 {len(chunks)} 块（目标块大小: {args.chunk_size:,} 字符）\n")

    for c in chunks:
        print(f"块 {c['index']:>3}/{len(chunks)} | 字符 {c['start']:>8,} - {c['end']:>8,} | {c['length']:>6,} 字 | {c['preview'][:60]}...")

    if args.extract:
        idx = args.extract - 1
        if 0 <= idx < len(chunks):
            c = chunks[idx]
            print(f"\n\n{'='*60}")
            print(f"块 {args.extract} 内容（字符 {c['start']}-{c['end']}）：")
            print('='*60)
            print(text[c['start']:c['end']])
        else:
            print(f"错误：块编号 {args.extract} 不存在（共 {len(chunks)} 块）")


if __name__ == '__main__':
    main()
