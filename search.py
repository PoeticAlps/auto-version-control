#!/usr/bin/env python3
"""
本地联网搜索 v2 - 无需API Key
用法: python3 search.py "搜索内容" [数量] [引擎]
引擎: baidu(默认) | bing | sogou | all
"""
import sys
import urllib.request
import urllib.parse
import re
import json
import os
from html import unescape
from datetime import datetime

SEARCH_ENGINES = {
    'baidu': '百度',
    'bing': '必应',
    'sogou': '搜狗',
}

def get_headers():
    return {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'identity',
    }

def search_baidu(query, num=5):
    """百度搜索"""
    url = f"https://www.baidu.com/s?wd={urllib.parse.quote(query)}&rn={num}&ie=utf-8"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        results = []
        # 模式1: 标准结果
        pattern = r'<h3[^>]*>.*?<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>'
        for link, title in re.findall(pattern, html, re.S)[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title and len(title) > 2:
                results.append({'title': unescape(title), 'url': link, 'source': 'baidu'})
        
        # 模式2: 备用提取
        if len(results) < 2:
            pattern2 = r'<h3[^>]*class="t"[^>]*>(.*?)</h3>'
            for title in re.findall(pattern2, html, re.S)[:num]:
                title = re.sub(r'<[^>]+>', '', title).strip()
                if title and len(title) > 2:
                    results.append({'title': unescape(title), 'source': 'baidu'})
        
        return results[:num]
    except Exception as e:
        return [{'error': str(e), 'source': 'baidu'}]

def search_bing(query, num=5):
    """必应搜索"""
    url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}&count={num}"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        results = []
        # 提取结果
        items = re.findall(r'<li class="b_algo">(.*?)</li>', html, re.S)
        for item in items[:num]:
            title_match = re.search(r'<h2><a[^>]*>(.*?)</a></h2>', item, re.S)
            desc_match = re.search(r'<p[^>]*>(.*?)</p>', item, re.S)
            if title_match:
                title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
                desc = re.sub(r'<[^>]+>', '', desc_match.group(1)).strip() if desc_match else ''
                results.append({
                    'title': unescape(title),
                    'desc': unescape(desc)[:100],
                    'source': 'bing'
                })
        return results[:num]
    except Exception as e:
        return [{'error': str(e), 'source': 'bing'}]

def search_sogou(query, num=5):
    """搜狗搜索"""
    url = f"https://www.sogou.com/web?query={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        results = []
        # 提取结果
        pattern = r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>.*?</h3>'
        for title in re.findall(pattern, html, re.S)[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title and len(title) > 2:
                results.append({'title': unescape(title), 'source': 'sogou'})
        return results[:num]
    except Exception as e:
        return [{'error': str(e), 'source': 'sogou'}]

def save_history(query, results, history_file='search_history.json'):
    """保存搜索历史"""
    history = []
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        except:
            history = []
    
    history.insert(0, {
        'query': query,
        'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'count': len([r for r in results if 'error' not in r])
    })
    
    # 只保留最近50条
    history = history[:50]
    
    with open(history_file, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def main():
    if len(sys.argv) < 2:
        print("用法: python3 search.py '搜索内容' [数量] [引擎]")
        print("引擎: baidu(默认) | bing | sogou | all")
        print("示例: python3 search.py 'AI绘画' 5 all")
        sys.exit(1)
    
    query = sys.argv[1]
    num = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    engine = sys.argv[3] if len(sys.argv) > 3 else 'baidu'
    
    print(f"🔍 搜索: {query}")
    print(f"   引擎: {SEARCH_ENGINES.get(engine, engine)} | 数量: {num}")
    print("=" * 50)
    
    all_results = []
    
    if engine == 'all':
        # 多引擎搜索
        for eng in ['baidu', 'bing', 'sogou']:
            func = globals().get(f'search_{eng}')
            if func:
                results = func(query, num)
                all_results.extend(results)
    else:
        func = globals().get(f'search_{engine}')
        if func:
            all_results = func(query, num)
        else:
            print(f"❌ 未知引擎: {engine}")
            sys.exit(1)
    
    # 显示结果
    valid_results = [r for r in all_results if 'error' not in r]
    error_results = [r for r in all_results if 'error' in r]
    
    for i, r in enumerate(valid_results, 1):
        print(f"\n{i}. {r.get('title', '无标题')}")
        if r.get('desc'):
            print(f"   {r['desc']}")
        if r.get('url'):
            print(f"   🔗 {r['url'][:80]}")
        print(f"   📡 {r.get('source', 'unknown')}")
    
    if error_results:
        print(f"\n⚠️  {len(error_results)} 个引擎出错")
    
    print("\n" + "=" * 50)
    print(f"共 {len(valid_results)} 条结果")
    
    # 保存历史
    save_history(query, all_results)

if __name__ == '__main__':
    main()
