#!/usr/bin/env python3
"""
测试配置和模型选择
"""

from app.config import settings
from app.services.llm_service import LLMService

def test_config():
    """测试配置加载"""
    print("=== 配置信息 ===")
    print(f"默认LLM提供商: {settings.default_llm_provider}")
    print(f"温度设置: {settings.llm_temperature}")
    print(f"最大令牌数: {settings.llm_max_tokens}")
    print(f"Gemini模型: {settings.gemini_model}")
    print(f"OpenAI模型: {settings.openai_model}")
    print(f"临时目录: {settings.temp_directory}")
    
    # 检查API密钥
    print("\n=== API密钥状态 ===")
    if settings.gemini_api_key:
        print("✓ Gemini API密钥已配置")
    else:
        print("✗ Gemini API密钥未配置")
        
    if settings.openai_api_key:
        print("✓ OpenAI API密钥已配置")
    else:
        print("✗ OpenAI API密钥未配置")
    
    # 测试LLM服务
    print("\n=== LLM服务状态 ===")
    llm_service = LLMService()
    available_providers = llm_service.get_available_providers()
    
    if available_providers:
        print(f"可用的提供商: {', '.join(available_providers)}")
    else:
        print("警告: 没有可用的LLM提供商！")

if __name__ == "__main__":
    test_config()