from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class AnalysisRequest(BaseModel):
    agenda_filename: str = Field(..., description="temp目录中会议要约文件名")
    recording_filename: str = Field(..., description="temp目录中录音转写文件名")

class TagCategory(BaseModel):
    title: str = Field(..., description="主标签类别名称")
    content: str = Field(..., description="标签分析内容，包括匹配的标签和总结")
    tagList: str = Field(..., description="命中的标签列表，逗号分隔，不含#号")

class AnalysisResponse(BaseModel):
    categories: List[TagCategory] = Field(..., description="分析后的标签类别列表")

class LLMProvider(str, Enum):
    GEMINI = "gemini"
    OPENAI = "openai"

class TagType(str, Enum):
    PROCESS = "プロセス別タグ"
    WORK_TYPE = "工種・費目別タグ"
    KNOWLEDGE = "ナレッジ性・戦略性の高いタグ"
    DOCUMENT = "資料・データ連携用タグ"
    PERSON = "人物・部門・役割タグ"
    PURPOSE = "活用目的・展望タグ"