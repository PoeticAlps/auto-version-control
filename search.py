#!/usr/bin/env python3
"""
本地联网搜索 v3 - 无需API Key，零第三方依赖（urllib + re）

搜索路径（自动选择）:
  1. 优先: 本地 SearXNG JSON API —— 真实URL、多引擎聚合、无反爬
     默认 http://127.0.0.1:8888/search?format=json，可用环境变量 SEARXNG_URL 覆盖
  2. 降级: 百度/必应/搜狗 HTML 正则直抓（SearXNG 连接失败/非 JSON 时自动切换，stderr 提示）

用法: python3 search.py "搜索内容" [数量] [引擎]
引擎: baidu(默认) | bing | sogou | all
"""
import sys
import urllib.request
import urllib.parse
import re
import json
import os
from pathlib import Path
from html import unescape
from datetime import datetime

SEARXNG_URL = os.environ.get('SEARXNG_URL', 'http://127.0.0.1:8888')
# 历史文件固定落在脚本同目录，避免从任意目录调用时在当前目录散落历史文件
BASE_DIR = Path(__file__).resolve().parent
HISTORY_FILE = BASE_DIR / "search_history.json"

# 保证无论从哪个目录调用都能 import 到同目录的 webutil
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from webutil import decode_response  # noqa: E402

SEARCH_ENGINES = {
    'baidu': '百度',
    'bing': '必应',
    'sogou': '搜狗',
}

def get_headers():
    return {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'identity',
    }

# ---------------- 优先路径: SearXNG JSON API ----------------

def searxng_endpoint():
    """SEARXNG_URL 支持填根地址或以 /search 结尾的完整端点"""
    base = SEARXNG_URL.rstrip('/')
    if base.endswith('/search'):
        return base
    return base + '/search'

def search_searxng(query, num=5, engine=None):
    """调用本地 SearXNG JSON API。
    成功返回结果列表；连接失败/返回非 JSON 时返回 None（调用方降级到爬虫）。"""
    params = {'q': query, 'format': 'json'}
    if engine in SEARCH_ENGINES:
        params['engines'] = engine  # 指定引擎时让 SearXNG 只聚合该引擎
    url = searxng_endpoint() + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = decode_response(resp)
        data = json.loads(raw)
    except Exception as e:
        print(f"⚠️  SearXNG({SEARXNG_URL}) 不可用: {e}", file=sys.stderr)
        return None

    results = []
    for item in data.get('results', [])[:num]:
        eng_list = item.get('engines') or []
        source = 'searxng(' + '+'.join(eng_list) + ')' if eng_list else 'searxng'
        results.append({
            'title': (item.get('title') or '无标题').strip(),
            'url': item.get('url', ''),
            'desc': (item.get('content') or '')[:100],
            'source': source,
        })

    # SearXNG 返回空结果集 → 降级直抓（爬虫常能抓到更多）
    # 注意与"服务不可用"区分：不可用走上面的异常分支，这里是"连上了但没结果"
    if not results:
        if engine in SEARCH_ENGINES:
            print(f"⚠️  SearXNG 上没有 {engine} 引擎的结果，降级到直抓", file=sys.stderr)
        else:
            print("⚠️  SearXNG 返回 0 条结果，降级到直抓", file=sys.stderr)
        return None
    return results

# ---------------- 降级路径: 引擎 HTML 正则直抓 ----------------

def search_baidu(query, num=5):
    """百度搜索（HTML 正则，降级路径）"""
    url = f"https://www.baidu.com/s?wd={urllib.parse.quote(query)}&rn={num}&ie=utf-8"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = decode_response(resp)

        results = []
        # 模式1: 标准结果（百度返回的多是 /link?url=... 跳转链，保留并标注）
        pattern = r'<h3[^>]*>.*?<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>'
        for link, title in re.findall(pattern, html, re.S)[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title and len(title) > 2:
                r = {'title': unescape(title), 'url': link, 'source': 'baidu'}
                if 'baidu.com/link?' in link or 'baidu.php?' in link:
                    r['note'] = '(跳转链)'
                results.append(r)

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
    """必应搜索（HTML 正则，降级路径）"""
    url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}&count={num}"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = decode_response(resp)

        results = []
        # b_algo 的 li 可能带额外属性（data-id 等），属性后须容错
        items = re.findall(r'<li class="b_algo"[^>]*>(.*?)</li>', html, re.S)
        for item in items[:num]:
            title_match = re.search(r'<h2[^>]*><a[^>]*href="([^"]*)"[^>]*>(.*?)</a></h2>', item, re.S)
            desc_match = re.search(r'<p[^>]*>(.*?)</p>', item, re.S)
            if title_match:
                link = title_match.group(1)
                title = re.sub(r'<[^>]+>', '', title_match.group(2)).strip()
                desc = re.sub(r'<[^>]+>', '', desc_match.group(1)).strip() if desc_match else ''
                results.append({
                    'title': unescape(title),
                    'url': link,
                    'desc': unescape(desc)[:100],
                    'source': 'bing'
                })
        return results[:num]
    except Exception as e:
        return [{'error': str(e), 'source': 'bing'}]

def search_sogou(query, num=5):
    """搜狗搜索（HTML 正则，降级路径）"""
    url = f"https://www.sogou.com/web?query={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers=get_headers())
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = decode_response(resp)

        results = []
        # 搜狗结果链接在 h3 > a 的 href 中，多为站内相对跳转 /link?url=...
        pattern = r'<h3[^>]*>\s*<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>'
        for link, title in re.findall(pattern, html, re.S)[:num]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            if title and len(title) > 2:
                if link.startswith('/'):
                    link = 'https://www.sogou.com' + link
                r = {'title': unescape(title), 'url': link, 'source': 'sogou'}
                if '/link?' in link:
                    r['note'] = '(跳转链)'
                results.append(r)
        return results[:num]
    except Exception as e:
        return [{'error': str(e), 'source': 'sogou'}]

# ---------------- 历史记录 ----------------

def save_history(query, results, path_used, engine, history_file=HISTORY_FILE):
    """保存搜索历史：除 query 外记录来源路径、引擎和结果 URL，便于回查"""
    history_file = Path(history_file)
    history = []
    if history_file.exists():
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        except Exception:
            history = []

    ok_results = [r for r in results if 'error' not in r]
    history.insert(0, {
        'query': query,
        'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'engine': engine,                # 请求的引擎: baidu/bing/sogou/all
        'source': path_used,             # 搜索路径: searxng / crawler
        'count': len(ok_results),
        'urls': [r['url'] for r in ok_results if r.get('url')],
    })

    # 只保留最近50条
    history = history[:50]

    # 原子写：先写 .tmp 再 os.replace 替换，避免写到一半崩溃损坏历史文件
    tmp_file = history_file.with_name(history_file.name + ".tmp")
    try:
        with open(tmp_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_file, history_file)
    except OSError as e:
        print(f"⚠️  历史记录保存失败: {e}", file=sys.stderr)
        try:
            tmp_file.unlink()
        except OSError:
            pass

# ---------------- 主流程 ----------------

def main():
    if len(sys.argv) < 2:
        print("用法: python3 search.py '搜索内容' [数量] [引擎]")
        print("引擎: baidu(默认) | bing | sogou | all")
        print("搜索路径: 本地 SearXNG 优先(SEARXNG_URL, 默认 http://127.0.0.1:8888)，不可用自动降级爬虫")
        print("示例: python3 search.py 'AI绘画' 5 all")
        sys.exit(1)

    query = sys.argv[1]
    num = 5
    if len(sys.argv) > 2:
        try:
            num = int(sys.argv[2])
        except ValueError:
            print(f"❌ 数量必须是整数: {sys.argv[2]}")
            print("   用法: python3 search.py '搜索内容' [数量] [引擎]")
            sys.exit(1)
        if num < 1:
            print("❌ 数量必须 ≥ 1")
            sys.exit(1)
    engine = sys.argv[3] if len(sys.argv) > 3 else 'baidu'

    if engine != 'all' and engine not in SEARCH_ENGINES:
        print(f"❌ 未知引擎: {engine}")
        sys.exit(1)

    print(f"🔍 搜索: {query}")
    print(f"   引擎: {SEARCH_ENGINES.get(engine, '多引擎聚合')} | 数量: {num}")
    print(f"   搜索路径: SearXNG 聚合 ({searxng_endpoint()})")
    print("=" * 50)

    # 优先路径: 本地 SearXNG JSON API
    all_results = search_searxng(query, num, engine)
    path_used = 'searxng'

    # 降级路径: 引擎 HTML 正则直抓
    if all_results is None:
        path_used = 'crawler'
        print("   搜索路径: 引擎直抓（降级）", file=sys.stderr)
        all_results = []
        if engine == 'all':
            for eng in ('baidu', 'bing', 'sogou'):
                func = globals().get(f'search_{eng}')
                if func:
                    all_results.extend(func(query, num))
        else:
            func = globals().get(f'search_{engine}')
            if func:
                all_results = func(query, num)

    # 显示结果
    valid_results = [r for r in all_results if 'error' not in r]
    error_results = [r for r in all_results if 'error' in r]

    for i, r in enumerate(valid_results, 1):
        print(f"\n{i}. {r.get('title', '无标题')}")
        if r.get('desc'):
            print(f"   {r['desc']}")
        if r.get('url'):
            note = f" {r['note']}" if r.get('note') else ''
            print(f"   🔗 {r['url'][:80]}{note}")
        print(f"   📡 {r.get('source', 'unknown')}")

    if error_results:
        print(f"\n⚠️  {len(error_results)} 个引擎出错")

    print("\n" + "=" * 50)
    print(f"共 {len(valid_results)} 条结果")

    # 保存历史（含来源路径/引擎/结果URL）
    save_history(query, all_results, path_used, engine)

if __name__ == '__main__':
    main()
