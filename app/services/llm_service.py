import os
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
import google.generativeai as genai
from openai import AsyncOpenAI
from app.config import settings
from app.models import LLMProvider
import asyncio
import json
from app.logger import logger, log_with_context

class LLMInterface(ABC):
    """LLM提供商的抽象接口"""
    
    @abstractmethod
    async def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """从LLM生成响应"""
        pass

class GeminiProvider(LLMInterface):
    """Google Gemini实现"""
    
    def __init__(self, api_key: str, model_name: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
    
    async def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            # 如果存在系统提示词，则合并系统提示词和用户提示词
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # 在线程池中运行同步调用
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                self.model.generate_content,
                full_prompt
            )
            
            logger.debug(f"Gemini生成响应成功, 响应长度: {len(response.text)}")
            return response.text
        except Exception as e:
            logger.error(f"Gemini API调用失败: {str(e)}", exc_info=True)
            raise Exception(f"Gemini API错误: {str(e)}")

class OpenAIProvider(LLMInterface):
    """OpenAI GPT-4实现"""
    
    def __init__(self, api_key: str, model_name: str):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model_name
    
    async def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens
            )
            
            content = response.choices[0].message.content
            logger.debug(f"OpenAI生成响应成功, 响应长度: {len(content)}")
            return content
        except Exception as e:
            logger.error(f"OpenAI API调用失败: {str(e)}", exc_info=True)
            raise Exception(f"OpenAI API错误: {str(e)}")

class LLMService:
    """管理LLM操作的服务"""
    
    def __init__(self):
        self.providers: Dict[str, LLMInterface] = {}
        
        logger.info("初始化LLM服务")
        
        # 根据API密钥初始化可用的提供商
        if settings.gemini_api_key:
            try:
                self.providers[LLMProvider.GEMINI] = GeminiProvider(
                    settings.gemini_api_key, 
                    settings.gemini_model
                )
                logger.info(f"Gemini提供商初始化成功, 模型: {settings.gemini_model}")
            except Exception as e:
                logger.error(f"Gemini提供商初始化失败: {str(e)}")
        
        if settings.openai_api_key:
            try:
                self.providers[LLMProvider.OPENAI] = OpenAIProvider(
                    settings.openai_api_key,
                    settings.openai_model
                )
                logger.info(f"OpenAI提供商初始化成功, 模型: {settings.openai_model}")
            except Exception as e:
                logger.error(f"OpenAI提供商初始化失败: {str(e)}")
        
        # 设置默认提供商
        self.default_provider = settings.default_llm_provider
        logger.info(f"默认LLM提供商: {self.default_provider}, 可用提供商: {list(self.providers.keys())}")
    
    async def analyze_with_tags(
        self, 
        agenda_content: str, 
        recording_content: str,
        tags_definition: str,
        provider: Optional[str] = None
    ) -> str:
        """使用标签分类分析会议内容"""
        
        # 选择提供商
        provider_name = provider or self.default_provider
        if provider_name not in self.providers:
            available = list(self.providers.keys())
            if not available:
                logger.error("没有可用的LLM提供商")
                raise Exception("未配置LLM提供商。请设置API密钥。")
            provider_name = available[0]
            logger.warning(f"指定的提供商{provider}不可用，使用{provider_name}")
        
        llm = self.providers[provider_name]
        
        log_with_context(
            logger, "info",
            "开始调用LLM进行分析",
            provider=provider_name,
            agenda_length=len(agenda_content),
            recording_length=len(recording_content)
        )
        
        # 创建系统提示词
        system_prompt = """You are a meeting analysis expert. Your task is to analyze meeting agendas and recording transcripts, classify content according to provided tags, and generate detailed summaries for each matched tag.

Output format requirements:
1. Only output tag categories that have matched tags
2. For each matched tag, provide specific details on a new line
3. Merge multiple occurrences of the same tag into one entry
4. Use the exact format specified by the user

Be thorough in identifying relevant tags and provide detailed, specific summaries for each tag based on both the agenda and recording content."""
        
        # 创建用户提示词
        user_prompt = f"""Please analyze the following meeting agenda and recording transcript according to the tag system below.

Tag System:
{tags_definition}

Meeting Agenda:
{agenda_content}

Recording Transcript:
{recording_content}

Please analyze and classify the content according to the tags. For each main tag category that has matches:
- List ONLY the matched tags (not all tags in the category)
- Each matched tag should be on its own line
- Under each tag, provide specific details and summary with proper indentation
- If the same tag applies to multiple content pieces, merge them under one tag entry

Output the results as a JSON array with objects containing:
- "title": main tag category name
- "content": formatted text with matched tags and their details
- "tagList": comma-separated list of matched tags WITHOUT the # symbol

Example output:
[
  {{
    "title": "プロセス別タグ（会議内容の流れに対応）",
    "content": "#NET作成\\n NET作成プロセスにおいて、設計数量の確認を重点的に実施...\\n#設計数量確認\\n 設計数量について、図面と積算の相違点を確認...",
    "tagList": "NET作成,設計数量確認"
  }}
]

Example format for content field:
```
#tag1
 Detail about tag1 content including specific information from the meeting...
 Additional relevant information...
#tag2
 Detail about tag2 content including specific information from the meeting...
 More details if needed...
```

Important:
- Each tag in content starts with # and is on its own line
- Details are indented with a space
- When the same tag has multiple relevant contents, combine them under one tag entry
- tagList contains ONLY the tag names without # symbol, separated by commas
- Only include categories where tags were matched
- Return the result as a valid JSON array"""
        
        # 生成响应
        try:
            logger.debug(f"发送请求到{provider_name} LLM")
            response = await llm.generate_response(user_prompt, system_prompt)
            
            log_with_context(
                logger, "info",
                "LLM响应成功",
                provider=provider_name,
                response_length=len(response)
            )
            
            return response
        except Exception as e:
            log_with_context(
                logger, "error",
                "LLM调用失败",
                provider=provider_name,
                error=str(e)
            )
            raise
    
    def get_available_providers(self) -> List[str]:
        """获取可用的LLM提供商列表"""
        return list(self.providers.keys())