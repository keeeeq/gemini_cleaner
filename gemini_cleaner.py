# -*- coding: utf-8 -*-
"""
Gemini 数据清理工具
==================
将 Google Takeout 导出的 Gemini 活动记录 HTML 文件清洗并按月拆分为 Markdown。

使用方式:
    python gemini_cleaner.py <输入HTML文件路径>
    
示例:
    python gemini_cleaner.py "E:/Takeout/我的活动/Gemini Apps/我的活动记录.html"

输出:
    在输入文件同目录下创建 "gemini_cleaned" 文件夹，包含按月拆分的 Markdown 文件。
"""

import re
import sys
from pathlib import Path
from html import unescape
from collections import defaultdict

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("=" * 60)
    print("错误: 缺少依赖库 beautifulsoup4")
    print("请运行以下命令安装:")
    print("    pip install beautifulsoup4 lxml")
    print("=" * 60)
    sys.exit(1)


def html_to_markdown(html_content: str) -> str:
    """将 HTML 内容转换为 Markdown"""
    if not html_content:
        return ""
    
    text = str(html_content)
    
    # 处理代码块
    text = re.sub(r'<pre><code>(.*?)</code></pre>', r'\n```\n\1\n```\n', text, flags=re.DOTALL)
    text = re.sub(r'<code>(.*?)</code>', r'`\1`', text)
    
    # 处理标题
    text = re.sub(r'<h1[^>]*>(.*?)</h1>', r'\n# \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<h2[^>]*>(.*?)</h2>', r'\n## \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<h3[^>]*>(.*?)</h3>', r'\n### \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<h4[^>]*>(.*?)</h4>', r'\n#### \1\n', text, flags=re.DOTALL)
    
    # 处理加粗和斜体
    text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', text, flags=re.DOTALL)
    text = re.sub(r'<em>(.*?)</em>', r'*\1*', text, flags=re.DOTALL)
    
    # 处理链接
    text = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r'[\2](\1)', text, flags=re.DOTALL)
    
    # 处理列表
    text = re.sub(r'<li[^>]*><p>(.*?)</p></li>', r'- \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<ul[^>]*>', '', text)
    text = re.sub(r'</ul>', '\n', text)
    text = re.sub(r'<ol[^>]*>', '', text)
    text = re.sub(r'</ol>', '\n', text)
    
    # 处理段落和换行
    text = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n\n', text, flags=re.DOTALL)
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'<hr\s*/?>', '\n---\n', text)
    
    # 清理剩余 HTML 标签
    text = re.sub(r'<[^>]+>', '', text)
    
    # 处理 HTML 实体
    text = unescape(text)
    
    # 清理多余空行和空格
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    
    return text.strip()


def parse_conversation(content_cell) -> dict:
    """解析单条对话"""
    full_text = content_cell.get_text(separator='\n')
    
    # 提取 Prompt
    prompt = ""
    prompt_match = re.search(r'Prompted\s+(.+?)(?=\n\d{4}年)', full_text, re.DOTALL)
    if prompt_match:
        prompt = prompt_match.group(1).strip()
    
    # 提取时间戳
    timestamp = ""
    time_match = re.search(r'(\d{4}年\d+月\d+日\s+[\d:]+\s+\w+)', full_text)
    if time_match:
        timestamp = time_match.group(1)
    
    # 提取响应
    response = ""
    response_elements = content_cell.find_all(['p', 'h3', 'h4', 'ul', 'ol', 'pre', 'hr'])
    if response_elements:
        response_html = ''.join(str(el) for el in response_elements)
        response = html_to_markdown(response_html)
    
    return {
        'prompt': prompt,
        'timestamp': timestamp,
        'response': response
    }


def parse_html(html_path: Path) -> list:
    """解析 HTML 文件，提取所有对话"""
    print(f"📖 正在读取文件: {html_path.name}")
    
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    file_size_mb = len(html_content) / 1024 / 1024
    print(f"   文件大小: {file_size_mb:.2f} MB")
    print("🔍 正在解析 HTML...")
    
    soup = BeautifulSoup(html_content, 'lxml')
    outer_cells = soup.find_all('div', class_='outer-cell')
    print(f"   找到 {len(outer_cells)} 个对话块")
    
    conversations = []
    
    for i, outer_cell in enumerate(outer_cells):
        content_cells = outer_cell.find_all(
            'div', 
            class_=lambda x: x and 'content-cell' in x and 'mdl-cell--6-col' in x and 'text-right' not in x
        )
        
        for content_cell in content_cells:
            conv = parse_conversation(content_cell)
            if conv['prompt'] or conv['response']:
                conversations.append(conv)
        
        # 进度显示
        if (i + 1) % 500 == 0:
            print(f"   已处理 {i + 1}/{len(outer_cells)} 个对话块...")
    
    print(f"✅ 共解析到 {len(conversations)} 条对话")
    return conversations


def split_by_month(conversations: list) -> dict:
    """按月份分组对话"""
    monthly_convs = defaultdict(list)
    
    for conv in conversations:
        time_match = re.search(r'(\d{4})年(\d+)月', conv.get('timestamp', ''))
        if time_match:
            year = time_match.group(1)
            month = time_match.group(2).zfill(2)
            key = f"{year}-{month}"
        else:
            key = "未知日期"
        monthly_convs[key].append(conv)
    
    return monthly_convs


def generate_markdown(conversations: list, title: str) -> str:
    """生成 Markdown 内容"""
    md_lines = [
        f"# {title}\n",
        f"> 共 {len(conversations)} 条对话\n",
        "---\n"
    ]
    
    for i, conv in enumerate(conversations, 1):
        prompt = conv.get('prompt', '').strip()
        timestamp = conv.get('timestamp', '').strip()
        response = conv.get('response', '').strip()
        
        if not prompt and not response:
            continue
            
        md_lines.append(f"\n## 对话 {i}\n")
        
        if timestamp:
            md_lines.append(f"**时间**: {timestamp}\n")
            
        if prompt:
            md_lines.append(f"\n### 🧑 用户\n")
            md_lines.append(f"{prompt}\n")
            
        if response:
            md_lines.append(f"\n### 🤖 Gemini\n")
            md_lines.append(f"{response}\n")
            
        md_lines.append("\n---\n")
    
    return '\n'.join(md_lines)


def save_monthly_files(monthly_convs: dict, output_dir: Path):
    """保存按月拆分的文件"""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sorted_months = sorted(monthly_convs.keys(), reverse=True)
    
    print(f"\n📁 输出目录: {output_dir}")
    print("📝 正在生成月度文件...")
    
    total_convs = 0
    
    for month_key in sorted_months:
        convs = monthly_convs[month_key]
        total_convs += len(convs)
        
        # 生成内容
        title = f"Gemini 活动记录 - {month_key}"
        content = generate_markdown(convs, title)
        
        # 保存文件
        output_file = output_dir / f"gemini_{month_key}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        file_size_kb = len(content) / 1024
        print(f"   ✓ {month_key}: {len(convs):4d} 条对话, {file_size_kb:7.1f} KB")
    
    # 生成索引文件
    index_lines = [
        "# Gemini 活动记录索引\n",
        f"> 共 {total_convs} 条对话，分布在 {len(monthly_convs)} 个月\n",
        "---\n",
        "## 月份列表\n",
        "| 月份 | 对话数 | 文件 |",
        "|------|--------|------|"
    ]
    
    for month_key in sorted_months:
        count = len(monthly_convs[month_key])
        filename = f"gemini_{month_key}.md"
        index_lines.append(f"| {month_key} | {count} | [{filename}](./{filename}) |")
    
    index_file = output_dir / "README.md"
    with open(index_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(index_lines))
    
    print(f"   ✓ 索引文件: README.md")


def main():
    print("=" * 60)
    print("  Gemini 数据清理工具 v1.0")
    print("  将 Google Takeout HTML 转换为按月拆分的 Markdown")
    print("=" * 60)
    print()
    
    # 获取输入文件
    if len(sys.argv) < 2:
        # 尝试在当前目录查找
        current_dir = Path.cwd()
        html_files = list(current_dir.glob("*.html"))
        
        if html_files:
            input_path = html_files[0]
            print(f"📌 自动检测到 HTML 文件: {input_path.name}")
        else:
            print("用法: python gemini_cleaner.py <输入HTML文件路径>")
            print()
            print("示例:")
            print('  python gemini_cleaner.py "我的活动记录.html"')
            sys.exit(1)
    else:
        input_path = Path(sys.argv[1])
    
    # 检查文件存在
    if not input_path.exists():
        print(f"❌ 错误: 文件不存在: {input_path}")
        sys.exit(1)
    
    # 设置输出目录
    output_dir = input_path.parent / "gemini_cleaned"
    
    # 执行转换
    print()
    conversations = parse_html(input_path)
    
    if not conversations:
        print("❌ 未找到任何对话，请检查输入文件格式")
        sys.exit(1)
    
    monthly_convs = split_by_month(conversations)
    print(f"📊 按月份分组: {len(monthly_convs)} 个月份")
    
    save_monthly_files(monthly_convs, output_dir)
    
    print()
    print("=" * 60)
    print("✅ 转换完成!")
    print(f"   输出目录: {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
