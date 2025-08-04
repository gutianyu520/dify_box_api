#!/usr/bin/env python3
"""
查看和分析日志的工具脚本
"""

import sys
import re
from datetime import datetime
from pathlib import Path
import argparse

def parse_log_line(line):
    """解析传统格式的日志行"""
    # 日志格式: 2024-01-01 10:00:00 - module - LEVEL    - [file.py:123] - func() - message
    pattern = r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) - ([\w.]+) - (\w+)\s*- \[([^\]]+)\] - (\w+)\(\) - (.*)$'
    match = re.match(pattern, line)
    
    if match:
        return {
            'timestamp': match.group(1),
            'module': match.group(2),
            'level': match.group(3),
            'location': match.group(4),
            'function': match.group(5),
            'message': match.group(6)
        }
    return None

def get_color(level):
    """根据日志级别返回颜色代码"""
    colors = {
        'ERROR': '\033[91m',     # 红色
        'WARNING': '\033[93m',   # 黄色
        'INFO': '\033[92m',      # 绿色
        'DEBUG': '\033[94m'      # 蓝色
    }
    return colors.get(level, '\033[0m')

def view_logs(log_file=None, filter_level=None, filter_module=None, tail=False, lines=50):
    """查看日志文件"""
    if not log_file:
        # 获取最新的日志文件（匹配带日期的文件名）
        log_files = list(Path("logs").glob("meeting_analysis_*.log"))
        if not log_files:
            print("没有找到日志文件")
            return
        # 按文件名排序（日期格式确保最新的在最后）
        log_file = sorted(log_files)[-1]
    else:
        log_file = Path(log_file)
    
    print(f"查看日志文件: {log_file}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        all_lines = f.readlines()
        
        # 如果使用tail模式，只显示最后N行
        if tail:
            all_lines = all_lines[-lines:]
        
        for line in all_lines:
            line = line.strip()
            if not line:
                continue
                
            log_entry = parse_log_line(line)
            
            if log_entry:
                # 应用过滤
                if filter_level and log_entry['level'] != filter_level:
                    continue
                if filter_module and filter_module not in log_entry['module']:
                    continue
                
                # 格式化输出
                color = get_color(log_entry['level'])
                reset = '\033[0m'
                
                print(f"{color}{log_entry['timestamp']} - {log_entry['level']:<8} - "
                      f"[{log_entry['location']}] - {log_entry['message']}{reset}")
            else:
                # 对于多行日志（如堆栈跟踪），直接输出
                if any(keyword in line for keyword in ['Traceback', 'File', 'Error:', 'Exception']):
                    print(f"\033[91m  {line}\033[0m")  # 红色显示错误相关行
                else:
                    print(f"  {line}")

def view_errors():
    """查看错误日志"""
    print("=== 错误日志 ===\n")
    
    # 获取最新的错误日志文件
    error_files = list(Path("logs").glob("errors_*.log"))
    if not error_files:
        print("没有错误日志")
        return
    
    error_file = sorted(error_files)[-1]
    print(f"查看错误日志: {error_file}\n")
    
    with open(error_file, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # 按分隔符分割错误条目
    errors = content.split('-' * 80)
    
    for error in errors[-10:]:  # 显示最近10个错误
        if error.strip():
            print(f"\033[91m{error.strip()}\033[0m")
            print("-" * 80)

def analyze_logs():
    """分析日志统计信息"""
    print("=== 日志分析 ===\n")
    
    log_files = list(Path("logs").glob("meeting_analysis_*.log"))
    if not log_files:
        print("没有找到日志文件")
        return
    
    stats = {
        'total': 0,
        'by_level': {},
        'by_module': {},
        'by_function': {},
        'requests': 0,
        'errors': 0,
        'process_times': []
    }
    
    for log_file in log_files:
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                log_entry = parse_log_line(line.strip())
                if not log_entry:
                    continue
                
                stats['total'] += 1
                
                # 按级别统计
                level = log_entry['level']
                stats['by_level'][level] = stats['by_level'].get(level, 0) + 1
                
                # 按模块统计
                module = log_entry['module']
                stats['by_module'][module] = stats['by_module'].get(module, 0) + 1
                
                # 按函数统计
                func = log_entry['function']
                stats['by_function'][func] = stats['by_function'].get(func, 0) + 1
                
                # 统计请求
                if '收到请求' in log_entry['message']:
                    stats['requests'] += 1
                
                # 统计错误
                if level == 'ERROR':
                    stats['errors'] += 1
                
                # 提取处理时间
                time_match = re.search(r'process_time=([\d.]+)s', log_entry['message'])
                if time_match:
                    stats['process_times'].append(float(time_match.group(1)))
    
    # 输出统计结果
    print(f"总日志条数: {stats['total']:,}")
    print(f"总请求数: {stats['requests']:,}")
    print(f"错误数: {stats['errors']:,}")
    
    if stats['process_times']:
        avg_time = sum(stats['process_times']) / len(stats['process_times'])
        max_time = max(stats['process_times'])
        min_time = min(stats['process_times'])
        print(f"\n处理时间统计:")
        print(f"  平均: {avg_time:.3f}秒")
        print(f"  最快: {min_time:.3f}秒")
        print(f"  最慢: {max_time:.3f}秒")
    
    print("\n按级别统计:")
    for level in ['DEBUG', 'INFO', 'WARNING', 'ERROR']:
        count = stats['by_level'].get(level, 0)
        if count > 0:
            percentage = (count / stats['total']) * 100
            print(f"  {level:<8}: {count:>6,} ({percentage:>5.1f}%)")
    
    print("\n按模块统计 (前10):")
    sorted_modules = sorted(stats['by_module'].items(), key=lambda x: x[1], reverse=True)[:10]
    for module, count in sorted_modules:
        percentage = (count / stats['total']) * 100
        print(f"  {module:<20}: {count:>6,} ({percentage:>5.1f}%)")
    
    print("\n最频繁的函数调用 (前10):")
    sorted_funcs = sorted(stats['by_function'].items(), key=lambda x: x[1], reverse=True)[:10]
    for func, count in sorted_funcs:
        print(f"  {func:<20}: {count:>6,}")

def follow_logs(log_file=None):
    """实时跟踪日志（类似tail -f）"""
    import time
    
    if not log_file:
        log_files = list(Path("logs").glob("meeting_analysis_*.log"))
        if not log_files:
            print("没有找到日志文件")
            return
        log_file = sorted(log_files)[-1]
    else:
        log_file = Path(log_file)
    
    print(f"实时跟踪日志: {log_file}")
    print("按 Ctrl+C 停止\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        # 移到文件末尾
        f.seek(0, 2)
        
        try:
            while True:
                line = f.readline()
                if line:
                    log_entry = parse_log_line(line.strip())
                    if log_entry:
                        color = get_color(log_entry['level'])
                        reset = '\033[0m'
                        print(f"{color}{log_entry['timestamp']} - {log_entry['level']:<8} - "
                              f"{log_entry['message']}{reset}")
                else:
                    time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n停止跟踪")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="日志查看和分析工具")
    parser.add_argument('command', choices=['view', 'tail', 'errors', 'analyze', 'follow'], 
                       help="命令: view(查看), tail(查看末尾), errors(错误), analyze(分析), follow(实时)")
    parser.add_argument('--file', '-f', help="指定日志文件")
    parser.add_argument('--level', '-l', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help="过滤日志级别")
    parser.add_argument('--module', '-m', help="过滤模块名")
    parser.add_argument('--lines', '-n', type=int, default=50, help="tail命令显示的行数")
    
    args = parser.parse_args()
    
    if args.command == 'view':
        view_logs(args.file, args.level, args.module)
    elif args.command == 'tail':
        view_logs(args.file, args.level, args.module, tail=True, lines=args.lines)
    elif args.command == 'errors':
        view_errors()
    elif args.command == 'analyze':
        analyze_logs()
    elif args.command == 'follow':
        follow_logs(args.file)