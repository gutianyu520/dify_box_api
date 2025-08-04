import json
from typing import List, Dict, Any
import re
from app.models import TagCategory
from app.services.llm_service import LLMService
from app.tags import TAGS_DEFINITION, get_all_tags_formatted
from app.logger import logger, log_with_context

class AnalysisService:
    """使用标签分类分析会议内容的服务"""
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    async def analyze_meeting(
        self, 
        agenda_content: str, 
        recording_content: str
    ) -> List[TagCategory]:
        """分析会议要约和录音，返回分类后的标签"""
        
        logger.info("开始会议内容分析")
        
        # 获取格式化的标签用于LLM
        tags_definition = get_all_tags_formatted()
        logger.debug(f"加载了{len(TAGS_DEFINITION)}个标签类别")
        
        # 调用LLM服务进行分析
        logger.info("调用LLM服务进行标签分析")
        llm_response = await self.llm_service.analyze_with_tags(
            agenda_content=agenda_content,
            recording_content=recording_content,
            tags_definition=tags_definition
        )
        
        # 解析LLM响应
        logger.info("开始解析LLM响应")
        try:
            # 尝试从响应中提取JSON
            json_match = re.search(r'\[[\s\S]*\]', llm_response)
            if json_match:
                json_str = json_match.group()
                logger.debug(f"找到JSON数组，长度: {len(json_str)}")
                parsed_data = json.loads(json_str)
            else:
                # 如果没有找到JSON数组，尝试解析整个响应
                logger.debug("未找到JSON数组格式，尝试解析整个响应")
                parsed_data = json.loads(llm_response)
            
            logger.info(f"成功解析JSON，包含{len(parsed_data)}个项目")
            
            # 转换为TagCategory对象
            result = []
            for item in parsed_data:
                if isinstance(item, dict) and 'title' in item and 'content' in item:
                    # 如果LLM没有返回tagList，从content中提取
                    tag_list = item.get('tagList', '')
                    if not tag_list and 'content' in item:
                        # 从content中提取所有以#开头的标签
                        tags = re.findall(r'#(\S+)', item['content'])
                        tag_list = ','.join(tags)
                    
                    result.append(TagCategory(
                        title=item['title'],
                        content=item['content'],
                        tagList=tag_list
                    ))
            
            logger.debug(f"转换为{len(result)}个TagCategory对象")
            
            # 验证只包含匹配的类别
            result = self._filter_valid_categories(result)
            
            log_with_context(
                logger, "info",
                "分析完成",
                total_categories=len(result),
                categories=[cat.title for cat in result]
            )
            
            return result
            
        except json.JSONDecodeError as e:
            logger.warning(f"JSON解析失败: {str(e)}，尝试文本解析")
            # 如果JSON解析失败，尝试从文本创建结构化响应
            return self._parse_text_response(llm_response)
        except Exception as e:
            logger.error(f"解析分析响应时出错: {str(e)}", exc_info=True)
            raise Exception(f"解析分析响应时出错: {str(e)}")
    
    def _filter_valid_categories(self, categories: List[TagCategory]) -> List[TagCategory]:
        """过滤以确保只包含有匹配标签的类别"""
        valid_categories = []
        
        logger.debug(f"开始过滤有效类别，输入{len(categories)}个类别")
        
        for category in categories:
            # 检查类别标题是否存在于我们的标签定义中
            if category.title in TAGS_DEFINITION:
                # 检查内容是否包含标签（以#开头）
                if "#" in category.content:
                    valid_categories.append(category)
                    logger.debug(f"有效类别: {category.title}")
                else:
                    logger.debug(f"类别{category.title}没有匹配的标签，被过滤")
            else:
                logger.warning(f"未知类别: {category.title}")
        
        logger.info(f"过滤后保留{len(valid_categories)}个有效类别")
        return valid_categories
    
    def _parse_text_response(self, text_response: str) -> List[TagCategory]:
        """非JSON响应的备用解析器"""
        logger.info("使用文本解析器处理响应")
        result = []
        
        # 尝试解析结构化文本响应
        lines = text_response.split('\n')
        current_title = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            
            # 检查这是否是一个类别标题
            if line in TAGS_DEFINITION:
                # 如果存在，保存上一个类别
                if current_title and current_content:
                    content_text = '\n'.join(current_content)
                    if "#" in content_text:
                        # 提取标签列表
                        tags = re.findall(r'#(\S+)', content_text)
                        tag_list = ','.join(tags)
                        
                        result.append(TagCategory(
                            title=current_title,
                            content=content_text,
                            tagList=tag_list
                        ))
                
                # 开始新类别
                current_title = line
                current_content = []
            elif current_title and line:
                current_content.append(line)
        
        # 保存最后一个类别
        if current_title and current_content:
            content_text = '\n'.join(current_content)
            if "#" in content_text:
                # 提取标签列表
                tags = re.findall(r'#(\S+)', content_text)
                tag_list = ','.join(tags)
                
                result.append(TagCategory(
                    title=current_title,
                    content=content_text,
                    tagList=tag_list
                ))
        
        return result
    
    def format_analysis_output(self, categories: List[TagCategory]) -> Dict[str, Any]:
        """格式化分析输出以便展示"""
        return {
            "analysis_results": [
                {
                    "title": category.title,
                    "content": category.content
                }
                for category in categories
            ],
            "total_categories_matched": len(categories)
        }