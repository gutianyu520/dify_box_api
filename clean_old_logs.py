#!/usr/bin/env python3
"""
清理旧日志文件的工具脚本
"""

import os
from pathlib import Path
from datetime import datetime, timedelta
import argparse

def clean_old_logs(days_to_keep=30, dry_run=False):
    """
    清理超过指定天数的日志文件
    
    Args:
        days_to_keep: 保留最近多少天的日志
        dry_run: 是否只显示将要删除的文件而不实际删除
    """
    logs_dir = Path("logs")
    if not logs_dir.exists():
        print("日志目录不存在")
        return
    
    # 计算截止日期
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    cutoff_str = cutoff_date.strftime('%Y%m%d')
    
    print(f"清理 {cutoff_date.strftime('%Y-%m-%d')} 之前的日志文件")
    print(f"保留最近 {days_to_keep} 天的日志\n")
    
    deleted_count = 0
    total_size = 0
    
    # 查找所有日志文件
    patterns = ["meeting_analysis_*.log", "errors_*.log"]
    
    for pattern in patterns:
        for log_file in logs_dir.glob(pattern):
            # 从文件名提取日期
            filename = log_file.name
            try:
                # 提取日期部分 (YYYYMMDD)
                date_match = filename.split('_')[-1].split('.')[0]
                if len(date_match) == 8 and date_match.isdigit():
                    file_date = date_match
                    
                    # 比较日期
                    if file_date < cutoff_str:
                        file_size = log_file.stat().st_size
                        total_size += file_size
                        
                        if dry_run:
                            print(f"[预览] 将删除: {log_file} ({file_size/1024:.1f} KB)")
                        else:
                            print(f"删除: {log_file} ({file_size/1024:.1f} KB)")
                            log_file.unlink()
                        
                        deleted_count += 1
            except Exception as e:
                print(f"处理文件 {log_file} 时出错: {e}")
    
    # 显示统计信息
    print(f"\n{'预览模式 - ' if dry_run else ''}统计:")
    print(f"{'将' if dry_run else '已'}删除文件数: {deleted_count}")
    print(f"{'将' if dry_run else '已'}释放空间: {total_size/1024/1024:.2f} MB")
    
    if dry_run and deleted_count > 0:
        print("\n使用 --execute 参数来实际删除这些文件")

def list_logs():
    """列出所有日志文件及其大小"""
    logs_dir = Path("logs")
    if not logs_dir.exists():
        print("日志目录不存在")
        return
    
    log_files = []
    total_size = 0
    
    for log_file in logs_dir.glob("*.log"):
        size = log_file.stat().st_size
        mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
        log_files.append((log_file.name, size, mtime))
        total_size += size
    
    # 按日期排序
    log_files.sort(key=lambda x: x[2])
    
    print("日志文件列表:\n")
    print(f"{'文件名':<40} {'大小':>10} {'修改时间':>20}")
    print("-" * 75)
    
    for filename, size, mtime in log_files:
        size_str = f"{size/1024:.1f} KB" if size < 1024*1024 else f"{size/1024/1024:.1f} MB"
        print(f"{filename:<40} {size_str:>10} {mtime.strftime('%Y-%m-%d %H:%M:%S'):>20}")
    
    print("-" * 75)
    print(f"总计: {len(log_files)} 个文件, {total_size/1024/1024:.2f} MB")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="日志文件清理工具")
    parser.add_argument('command', choices=['clean', 'list'], 
                       help="命令: clean(清理旧日志), list(列出所有日志)")
    parser.add_argument('--days', '-d', type=int, default=30,
                       help="保留最近多少天的日志 (默认: 30)")
    parser.add_argument('--execute', action='store_true',
                       help="实际执行删除操作（默认只预览）")
    
    args = parser.parse_args()
    
    if args.command == 'clean':
        clean_old_logs(days_to_keep=args.days, dry_run=not args.execute)
    elif args.command == 'list':
        list_logs()