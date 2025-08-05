from boxsdk import JWTAuth, Client
from boxsdk.exception import BoxAPIException
import json
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
import io
from app.config import settings
from app.logger import logger, log_with_context


class BoxService:
    def __init__(self):
        """初始化Box服务"""
        self.client: Optional[Client] = None
        self.is_available = False
        self._initialize_client()
    
    def _initialize_client(self):
        """使用JWT认证初始化Box客户端"""
        try:
            # 检查配置路径
            if not settings.box_config_path:
                raise ValueError("BOX_CONFIG_PATH environment variable is not set")
            
            if not os.path.exists(settings.box_config_path):
                raise FileNotFoundError(f"Box config file not found: {settings.box_config_path}")
            
            # 读取配置文件
            with open(settings.box_config_path, 'r') as config_file:
                config = json.load(config_file)
            
            # 创建JWT认证对象
            auth = JWTAuth.from_settings_dictionary(config)
            
            # 创建Box客户端
            self.client = Client(auth)
            
            # 验证连接
            current_user = self.client.user().get()
            log_with_context(
                logger, "info",
                "Box服务初始化成功",
                user_id=current_user.id,
                user_name=current_user.name
            )
            self.is_available = True
            
        except Exception as e:
            log_with_context(
                logger, "error",
                "Box服务初始化失败",
                error=str(e)
            )
            self.is_available = False
            # 不再抛出异常，允许应用继续运行
    
    def _get_or_create_folder(self, folder_name: str, parent_folder_id: str = '0') -> str:
        """获取或创建文件夹"""
        try:
            # 在父文件夹中搜索是否存在同名文件夹
            parent_folder = self.client.folder(parent_folder_id)
            items = parent_folder.get_items()
            
            for item in items:
                if item.type == 'folder' and item.name == folder_name:
                    logger.info(f"文件夹已存在: {folder_name}, ID: {item.id}")
                    return item.id
            
            # 如果不存在，创建新文件夹
            new_folder = parent_folder.create_subfolder(folder_name)
            logger.info(f"创建新文件夹: {folder_name}, ID: {new_folder.id}")
            return new_folder.id
            
        except BoxAPIException as e:
            log_with_context(
                logger, "error",
                f"创建文件夹失败: {folder_name}",
                error=str(e),
                status_code=e.status
            )
            raise
    
    def upload_file(self, file_content: bytes, file_name: str, folder_id: str) -> Dict[str, Any]:
        """上传文件到指定文件夹"""
        try:
            # 创建文件流
            file_stream = io.BytesIO(file_content)
            
            # 检查文件是否已存在
            folder = self.client.folder(folder_id)
            items = folder.get_items()
            
            for item in items:
                if item.type == 'file' and item.name == file_name:
                    # 如果文件已存在，更新文件
                    logger.info(f"文件已存在，更新文件: {file_name}")
                    updated_file = self.client.file(item.id).update_contents_with_stream(file_stream)
                    return {
                        'id': updated_file.id,
                        'name': updated_file.name,
                        'size': updated_file.size,
                        'action': 'updated'
                    }
            
            # 上传新文件
            uploaded_file = folder.upload_stream(file_stream, file_name)
            logger.info(f"上传新文件成功: {file_name}, ID: {uploaded_file.id}")
            
            return {
                'id': uploaded_file.id,
                'name': uploaded_file.name,
                'size': uploaded_file.size,
                'action': 'created'
            }
            
        except BoxAPIException as e:
            log_with_context(
                logger, "error",
                f"上传文件失败: {file_name}",
                error=str(e),
                status_code=e.status
            )
            raise
    
    def add_tags_to_file(self, file_id: str, tags: List[str]):
        """为文件添加标签"""
        try:
            file = self.client.file(file_id)
            
            # Box API 使用逗号分隔的标签字符串
            tags_string = ','.join(tags)
            
            # 更新文件标签
            file.update_info(data={'tags': tags_string})
            
            logger.info(f"为文件 {file_id} 添加标签成功: {tags}")
            
        except BoxAPIException as e:
            log_with_context(
                logger, "error",
                f"添加标签失败，文件ID: {file_id}",
                error=str(e),
                status_code=e.status,
                tags=tags
            )
            raise
    
    async def upload_analysis_results(self, 
                                    analysis_results: List[Any], 
                                    temp_files: Dict[str, str],
                                    request_id: str) -> Dict[str, Any]:
        """上传分析结果和原始文件到Box"""
        # 检查Box服务是否可用
        if not self.is_available:
            return {
                'status': 'failed',
                'error': 'Box service is not available. Please check Box configuration and authorization.'
            }
        
        try:
            # 创建日期文件夹
            date_str = datetime.now().strftime("%Y%m%d")
            folder_name = f"{settings.box_upload_folder_prefix}{date_str}"
            folder_id = self._get_or_create_folder(folder_name)
            
            upload_results = {
                'folder_name': folder_name,
                'folder_id': folder_id,
                'files': [],
                'status': 'success'
            }
            
            # 上传temp目录下的原始文件
            for file_type, file_path in temp_files.items():
                try:
                    with open(file_path, 'rb') as f:
                        content = f.read()
                    
                    file_name = os.path.basename(file_path)
                    result = self.upload_file(content, file_name, folder_id)
                    
                    upload_results['files'].append({
                        'type': file_type,
                        'name': file_name,
                        'id': result['id'],
                        'action': result['action']
                    })
                    
                except Exception as e:
                    log_with_context(
                        logger, "error",
                        f"上传原始文件失败: {file_path}",
                        error=str(e),
                        request_id=request_id
                    )
            
            # 上传分析结果文件
            for result in analysis_results:
                try:
                    # 创建文件名和内容
                    file_name = f"{result.title}.txt"
                    file_content = result.content.encode('utf-8')
                    
                    # 上传文件
                    upload_result = self.upload_file(file_content, file_name, folder_id)
                    file_id = upload_result['id']
                    
                    # 处理标签
                    if result.tagList:
                        tags = [tag.strip() for tag in result.tagList.split(',')]
                        self.add_tags_to_file(file_id, tags)
                    
                    upload_results['files'].append({
                        'type': 'analysis_result',
                        'name': file_name,
                        'id': file_id,
                        'action': upload_result['action'],
                        'tags': tags if result.tagList else []
                    })
                    
                except Exception as e:
                    log_with_context(
                        logger, "error",
                        f"上传分析结果文件失败: {result.title}",
                        error=str(e),
                        request_id=request_id
                    )
                    upload_results['status'] = 'partial_success'
            
            log_with_context(
                logger, "info",
                "Box上传任务完成",
                request_id=request_id,
                folder_name=folder_name,
                files_count=len(upload_results['files']),
                status=upload_results['status']
            )
            
            return upload_results
            
        except Exception as e:
            log_with_context(
                logger, "error",
                "Box上传任务失败",
                error=str(e),
                request_id=request_id
            )
            return {
                'status': 'failed',
                'error': str(e)
            }