#!/usr/bin/env python3
"""
导出OpenAPI规范为JSON文件
"""

import json
from main import app

def export_openapi():
    """导出FastAPI应用的OpenAPI规范"""
    # 获取OpenAPI schema
    openapi_schema = app.openapi()
    
    # 添加服务器配置
    if "servers" not in openapi_schema:
        openapi_schema["servers"] = [
            {
                "url": "http://localhost:8000",
                "description": "本地开发服务器"
            }
        ]
    
    # 保存为JSON文件
    with open("openapi_auto_generated.json", "w", encoding="utf-8") as f:
        json.dump(openapi_schema, f, ensure_ascii=False, indent=2)
    
    print("OpenAPI规范已导出到: openapi_auto_generated.json")
    print("\n可以将此文件导入到Dify中使用")
    print("\n注意：")
    print("1. 导入前请确保服务正在运行")
    print("2. 根据实际部署情况修改servers中的URL")
    print("3. 在Dify中配置时可能需要设置认证信息（如果有）")

if __name__ == "__main__":
    export_openapi()