#!/usr/bin/env python3
"""
网页抓取 - 无需API Key
用法: python3 scraper.py "网址" [选择器]
示例: python3 scraper.py "https://example.com" "h1"
"""
import sys
import urllib.request
import re
from pathlib import Path
from html import unescape

# 保证无论从哪个目录调用都能 import 到同目录的 webutil
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from webutil import decode_response  # noqa: E402

def fetch(url, selector=None):
    """抓取网页内容"""
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    })

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = decode_response(resp)
        
        if selector:
            # 简单的正则选择器
            if selector.startswith('<'):
                # 标签选择器如 <h1> <p> <title>
                tag = selector.strip('<>')
                pattern = f'<{tag}[^>]*>(.*?)</{tag}>'
                matches = re.findall(pattern, html, re.S)
                return [re.sub(r'<[^>]+>', '', m).strip() for m in matches if m.strip()]
            else:
                # class选择器如 .title #content
                return [f"选择器 '{selector}' 需要安装beautifulsoup4"]
        else:
            # 返回纯文本
            text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.S)
            text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.S)
            text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return [text[:2000]]
    except Exception as e:
        return [f"❌ 错误: {e}"]

def main():
    if len(sys.argv) < 2:
        print("用法: python3 scraper.py '网址' [选择器]")
        print("选择器: 标签如 h1,p,a | 或不指定获取全文")
        sys.exit(1)
    
    url = sys.argv[1]
    selector = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"🌐 抓取: {url}")
    if selector:
        print(f"   选择器: {selector}")
    print("=" * 50)
    
    results = fetch(url, selector)
    
    for i, r in enumerate(results, 1):
        print(f"\n{i}. {r[:500]}")
    
    print("\n" + "=" * 50)

if __name__ == '__main__':
    main()
