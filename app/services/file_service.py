import os
from typing import Optional
from fastapi import UploadFile, HTTPException
import aiofiles
from abc import ABC, abstractmethod
from app.config import settings
from app.logger import logger, log_with_context

class FileReaderInterface(ABC):
    """文件读取抽象接口，支持不同数据源"""
    
    @abstractmethod
    async def read_file(self, file_identifier: str) -> str:
        """从数据源读取文件内容"""
        pass

class LocalFileReader(FileReaderInterface):
    """本地文件系统读取实现"""
    
    def __init__(self, base_path: str):
        self.base_path = base_path
        
    async def read_file(self, file_identifier: str) -> str:
        file_path = os.path.join(self.base_path, file_identifier)
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件未找到: {file_path}")
        
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            content = await f.read()
        
        return content

class APIFileReader(FileReaderInterface):
    """外部API文件读取实现（待开发）"""
    
    def __init__(self, api_endpoint: str, api_key: Optional[str] = None):
        self.api_endpoint = api_endpoint
        self.api_key = api_key
    
    async def read_file(self, file_identifier: str) -> str:
        # TODO: 实现API文件读取逻辑
        raise NotImplementedError("API文件读取功能尚未实现")

class FileService:
    """文件操作服务"""
    
    def __init__(self):
        # 默认使用本地文件读取器读取temp目录
        self.temp_reader = LocalFileReader(settings.temp_directory)
        # 未来：当API可用时可切换到APIFileReader
        # self.api_reader = APIFileReader("https://api.example.com", "api_key")
    
    async def read_uploaded_file(self, file: UploadFile) -> str:
        """读取上传文件的内容"""
        log_with_context(
            logger, "info",
            f"开始读取上传文件",
            filename=file.filename,
            content_type=file.content_type
        )
        
        try:
            # 检查文件大小
            contents = await file.read()
            file_size_mb = len(contents) / (1024 * 1024)
            
            log_with_context(
                logger, "debug",
                f"文件大小检查",
                filename=file.filename,
                size_mb=f"{file_size_mb:.2f}MB",
                max_size_mb=settings.max_file_size_mb
            )
            
            if file_size_mb > settings.max_file_size_mb:
                logger.warning(f"文件{file.filename}超过大小限制: {file_size_mb:.2f}MB")
                raise HTTPException(
                    status_code=413,
                    detail=f"文件过大。最大允许大小为 {settings.max_file_size_mb}MB"
                )
            
            # 解码内容
            text_content = contents.decode('utf-8')
            
            logger.info(f"成功读取文件{file.filename}, 内容长度: {len(text_content)}字符")
            return text_content
            
        except UnicodeDecodeError:
            logger.error(f"文件{file.filename}解码失败: 非UTF-8编码")
            raise HTTPException(
                status_code=400,
                detail="文件必须是有效的UTF-8文本文件"
            )
        except Exception as e:
            logger.error(f"读取文件{file.filename}时出错: {str(e)}", exc_info=True)
            raise
        finally:
            await file.close()
    
    async def read_temp_file(self, filename: str) -> str:
        """从temp目录读取文件"""
        logger.info(f"尝试从temp目录读取文件: {filename}")
        
        try:
            content = await self.temp_reader.read_file(filename)
            logger.info(f"成功读取temp文件{filename}, 内容长度: {len(content)}字符")
            return content
        except FileNotFoundError:
            logger.warning(f"temp目录中未找到文件: {filename}")
            raise HTTPException(
                status_code=404,
                detail=f"在temp目录中未找到文件: {filename}"
            )
        except Exception as e:
            logger.error(f"读取temp文件{filename}时出错: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"读取文件时出错: {str(e)}"
            )
    
    async def read_from_api(self, file_identifier: str) -> str:
        """从外部API读取文件的方法（待实现）"""
        # 当API可用时，取消注释并使用：
        # return await self.api_reader.read_file(file_identifier)
        raise NotImplementedError("API文件读取功能尚未可用")