#!/usr/bin/env python3
"""
本地联网搜索 - 无需API Key，无需Docker
用法: python3 search.py "搜索内容" [数量]
"""
import sys
import urllib.request
import urllib.parse
import re
import json
from html import unescape

def search_baidu(query, num=5):
    """百度搜索"""
    url = f"https://www.baidu.com/s?wd={urllib.parse.quote(query)}&rn={num}"
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cookie': 'BAIDUID=random',
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        results = []
        # 提取标题和链接
        pattern = r'<h3[^>]*class="t"[^>]*>.*?<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>'
        matches = re.findall(pattern, html, re.S)
        
        for link, title in matches[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title:
                results.append({
                    'title': unescape(title),
                    'url': link,
                })
        
        # 如果没找到，尝试另一种模式
        if not results:
            pattern2 = r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>'
            titles = re.findall(pattern2, html, re.S)
            for title in titles[:num]:
                title = re.sub(r'<[^>]+>', '', title).strip()
                if title:
                    results.append({'title': unescape(title)})
        
        return results
    except Exception as e:
        return [{'error': str(e)}]

def search_bing(query, num=5):
    """必应搜索"""
    url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}&count={num}"
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        results = []
        items = re.findall(r'<li class="b_algo".*?<h2><a[^>]*>(.*?)</a></h2>', html, re.S)
        for title in items[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title:
                results.append({'title': unescape(title)})
        return results
    except Exception as e:
        return [{'error': str(e)}]

def main():
    if len(sys.argv) < 2:
        print("用法: python3 search.py '搜索内容' [数量] [引擎]")
        print("引擎: baidu(默认) | bing")
        sys.exit(1)
    
    query = sys.argv[1]
    num = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    engine = sys.argv[3] if len(sys.argv) > 3 else 'baidu'
    
    print(f"🔍 搜索: {query} (引擎: {engine})")
    print("=" * 50)
    
    if engine == 'bing':
        results = search_bing(query, num)
    else:
        results = search_baidu(query, num)
    
    if not results:
        print("❌ 无结果")
        return
    
    for i, r in enumerate(results, 1):
        if 'error' in r:
            print(f"\n❌ 错误: {r['error']}")
        else:
            print(f"\n{i}. {r.get('title', '无标题')}")
            if r.get('url'):
                print(f"   🔗 {r['url'][:80]}")
    
    print("\n" + "=" * 50)
    print(f"共 {len(results)} 条结果")

if __name__ == '__main__':
    main()
