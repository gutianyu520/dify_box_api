#!/usr/bin/env python3
"""
会议分析API的简单测试脚本
"""

import requests
import json
import sys

def test_analyze_from_temp():
    """测试analyze_from_temp端点"""
    
    # API端点
    url = "http://localhost:8000/analyze_from_temp"
    
    # 请求负载
    payload = {
        "agenda_filename": "花王川崎工場 高濃度原水槽増設工事に関する説明_要約.txt",
        "recording_filename": "0018-01_2025-05-20_NET査定@（横浜土木）花王浮島＋JFE扇島カルバート　1008-20250520_150420-会議の録音_先頭15分_subtitles_new.txt"
    }
    
    try:
        # 发送请求
        response = requests.post(url, json=payload)
        
        # 检查响应
        if response.status_code == 200:
            print("========================================================")
            result = response.json()
            print(result)
            print("========================================================")
            print("分析成功！")
            print(f"匹配的类别总数: {len(result)}")
            print("\n结果:")
            for category in result:
                print(f"\n### {category['title']}")
                print(category['content'])
        else:
            print(f"错误: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("错误: 无法连接到API。请确保服务器正在运行。")
    except Exception as e:
        print(f"错误: {e}")

def test_health_check():
    """测试健康检查端点"""
    url = "http://localhost:8000/health"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            print("健康检查通过:", response.json())
        else:
            print("健康检查失败:", response.status_code)
    except Exception as e:
        print(f"健康检查错误: {e}")

if __name__ == "__main__":
    print("正在测试会议分析API...\n")
    
    # 测试健康检查
    print("1. 测试健康检查...")
    test_health_check()
    
    # 测试分析
    print("\n2. 测试会议分析...")
    test_analyze_from_temp()