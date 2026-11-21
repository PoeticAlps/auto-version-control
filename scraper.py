#!/usr/bin/env python3
"""
网页抓取 - 无需API Key
用法: python3 scraper.py "网址" [选择器]
示例: python3 scraper.py "https://example.com" "h1"

选择器:
  <h1>     标签选择器（正则）
  .title   class 选择器（标准库 html.parser，零第三方依赖）
  #main    id 选择器（标准库 html.parser，零第三方依赖）
"""
import sys
import urllib.request
import urllib.parse
import re
from pathlib import Path
from html import unescape
from html.parser import HTMLParser

# 保证无论从哪个目录调用都能 import 到同目录的 webutil
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from webutil import decode_response  # noqa: E402

# 无闭合标签的空元素，不进标签栈
VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
             'link', 'meta', 'param', 'source', 'track', 'wbr'}


class SelectorParser(HTMLParser):
    """class(.name) / id(#name) 选择器：收集命中元素的文本，支持嵌套标签。"""

    def __init__(self, selector):
        super().__init__(convert_charrefs=True)
        if selector.startswith('.'):
            self.want_class, self.want_id = selector[1:], None
        elif selector.startswith('#'):
            self.want_class, self.want_id = None, selector[1:]
        else:
            raise ValueError(f"不支持的选择器: {selector}")
        self.results = []
        self._stack = []          # [(tag, matched), ...] 已打开但未闭合的元素
        self._capture_depth = None  # 正在捕获的元素在栈中的深度(1 起)
        self._buf = []            # 捕获到的文本片段

    def _matches(self, attrs):
        attr = {k: (v or '') for k, v in attrs}
        if self.want_id is not None:
            return attr.get('id', '') == self.want_id
        return self.want_class in attr.get('class', '').split()

    def _finish_capture(self):
        text = re.sub(r'\s+', ' ', ''.join(self._buf)).strip()
        if text:
            self.results.append(text)
        self._capture_depth = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        matched = self._matches(attrs)
        self._stack.append((tag, matched))
        if matched and self._capture_depth is None:
            self._capture_depth = len(self._stack)
            self._buf = []

    def handle_startendtag(self, tag, attrs):
        # <br/> 之类自闭合元素没有文本
        return

    def handle_endtag(self, tag):
        # 找最近的同名开标签（容忍未闭合/错配标签）
        idx = None
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                idx = i
                break
        if idx is None:
            return
        del self._stack[idx:]
        # 捕获元素若在本次闭合范围内，则结束捕获
        if self._capture_depth is not None and self._capture_depth - 1 >= idx:
            self._finish_capture()

    def handle_data(self, data):
        if self._capture_depth is not None:
            self._buf.append(data)


def select_by_class_or_id(html, selector):
    """按 class(.name) / id(#name) 提取元素文本，返回字符串列表"""
    parser = SelectorParser(selector)
    parser.feed(html)
    parser.close()
    return parser.results


def check_url_scheme(url):
    """仅允许 http/https，拒绝 file:// 等本地协议"""
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ('http', 'https'):
        raise ValueError(f"仅支持 http/https 链接（当前协议: {scheme or '未指定'}）")


def fetch(url, selector=None):
    """抓取网页内容"""
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    })

    try:
        check_url_scheme(url)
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
            elif selector.startswith('.') or selector.startswith('#'):
                # class / id 选择器：标准库 HTMLParser，零第三方依赖
                return select_by_class_or_id(html, selector)
            else:
                return [f"❌ 不支持的选择器: {selector}（支持 <tag> / .class / #id）"]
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
        print("选择器: 标签如 h1,p,a | class 如 .title | id 如 #main | 不指定获取全文")
        sys.exit(1)

    url = sys.argv[1]
    selector = sys.argv[2] if len(sys.argv) > 2 else None

    # 入口校验：只允许 http/https
    try:
        check_url_scheme(url)
    except ValueError as e:
        print(f"❌ {e}: {url}", file=sys.stderr)
        print("   示例: python3 scraper.py 'https://example.com' 'h1'", file=sys.stderr)
        sys.exit(1)

    # 选择器格式校验
    if selector and not (selector.startswith('<') or selector.startswith('.') or selector.startswith('#')):
        print(f"❌ 不支持的选择器: {selector}", file=sys.stderr)
        print("   支持: <h1>（标签） / .title（class） / #main（id）", file=sys.stderr)
        sys.exit(1)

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
