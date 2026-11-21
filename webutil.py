#!/usr/bin/env python3
"""
网页响应解码工具（零第三方依赖，仅标准库）

被 search.py 与 scraper.py 共用，解决"一律按 utf-8 解码导致 GBK/GB2312 中文站点乱码"的问题。

解码顺序:
  1. 响应头 Content-Type 的 charset=   （如 "text/html; charset=gbk"）
  2. 回退 HTML 里的 <meta charset=...>  （含 http-equiv 形式）
  3. 回退 utf-8

任何情况下都不抛异常：未知编码回退 utf-8，解码错误用 errors='ignore' 兜底。
"""
import re

# "text/html; charset=gbk" / "charset=\"utf-8\""
CHARSET_RE = re.compile(r'charset\s*=\s*["\']?([\w\-]+)', re.I)
# <meta charset="gbk"> / <meta http-equiv="Content-Type" content="text/html; charset=gbk">
META_CHARSET_RE = re.compile(r'<meta[^>]+charset\s*=\s*["\']?([\w\-]+)', re.I)


def decode_response(resp, data=None):
    """按响应声明的 charset 解码，返回 str。

    resp: urllib 响应对象（需支持 .headers.get 与 .read）
    data: 已读出的字节；为 None 时自行读取
    """
    if data is None:
        data = resp.read()
    if isinstance(data, str):
        return data

    encoding = None

    # 1) 响应头 Content-Type
    content_type = ''
    try:
        content_type = resp.headers.get('Content-Type', '') or ''
    except Exception:
        content_type = ''
    m = CHARSET_RE.search(content_type)
    if m:
        encoding = m.group(1)

    # 2) 回退 HTML <meta charset>
    if not encoding:
        head = data[:4096].decode('ascii', errors='ignore')
        m = META_CHARSET_RE.search(head)
        if m:
            encoding = m.group(1)

    # 3) 回退 utf-8
    encoding = (encoding or 'utf-8').strip().lower()
    try:
        return data.decode(encoding, errors='ignore')
    except (LookupError, UnicodeDecodeError, TypeError):
        return data.decode('utf-8', errors='ignore')
