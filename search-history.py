#!/usr/bin/env python3
"""
查看搜索历史
用法: python3 search-history.py [数量]
"""
import json
import os
import sys

HISTORY_FILE = 'search_history.json'

def main():
    num = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    
    if not os.path.exists(HISTORY_FILE):
        print("📭 暂无搜索历史")
        return
    
    with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
        history = json.load(f)
    
    if not history:
        print("📭 暂无搜索历史")
        return
    
    print(f"📋 最近 {min(num, len(history))} 条搜索记录:")
    print("=" * 50)
    
    for i, item in enumerate(history[:num], 1):
        print(f"{i}. {item['query']}")
        src = item.get('source', '?')
        eng = item.get('engine', '?')
        print(f"   时间: {item['time']} | 结果: {item['count']}条 | 路径: {src} | 引擎: {eng}")
        urls = item.get('urls') or []
        for u in urls[:3]:
            print(f"   🔗 {u[:80]}")
        if len(urls) > 3:
            print(f"   ... 等共 {len(urls)} 条URL")
        print()
    
    print("=" * 50)
    print(f"共 {len(history)} 条记录")

if __name__ == '__main__':
    main()
