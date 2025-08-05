from fastapi import FastAPI, HTTPException, UploadFile, File, Request
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
import uvicorn
from pydantic import BaseModel
import time
import traceback
import json

from app.models import AnalysisRequest, AnalysisResponse, TagCategory
from app.services.file_service import FileService
from app.services.llm_service import LLMService
from app.services.analysis_service import AnalysisService
from app.services.box_service import BoxService
from app.config import settings
from app.logger import logger, log_with_context

app = FastAPI(
    title="会议分析API",
    description="基于标签分类的会议要约和录音分析API",
    version="1.0.0",
    openapi_version="3.0.0"
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录所有HTTP请求"""
    start_time = time.time()
    
    # 记录请求信息
    log_with_context(
        logger, "info", 
        f"收到请求: {request.method} {request.url.path}",
        client=request.client.host if request.client else "unknown",
        method=request.method,
        path=request.url.path,
        query_params=dict(request.query_params)
    )
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # 记录响应信息
        log_with_context(
            logger, "info",
            f"请求完成: {request.method} {request.url.path}",
            status_code=response.status_code,
            process_time=f"{process_time:.3f}s"
        )
        
        response.headers["X-Process-Time"] = str(process_time)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        log_with_context(
            logger, "error",
            f"请求处理失败: {request.method} {request.url.path}",
            error=str(e),
            traceback=traceback.format_exc(),
            process_time=f"{process_time:.3f}s"
        )
        raise

# 初始化服务
try:
    file_service = FileService()
    llm_service = LLMService()
    analysis_service = AnalysisService(llm_service)
    logger.info("核心服务初始化成功")
except Exception as e:
    logger.error(f"核心服务初始化失败: {str(e)}", exc_info=True)
    raise

# 初始化Box服务（可选）
try:
    box_service = BoxService()
    if box_service.is_available:
        logger.info("Box服务初始化成功")
    else:
        logger.warning("Box服务不可用，将跳过文件上传功能")
except Exception as e:
    logger.warning(f"Box服务初始化异常: {str(e)}")
    box_service = None

@app.get("/")
async def root():
    logger.info("访问根路径")
    return {"message": "会议分析API", "version": "1.0.0"}

@app.options("/{full_path:path}")
async def options_handler(full_path: str):
    """处理CORS预检请求"""
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        }
    )

@app.post("/analyze")
async def analyze_meeting(
    agenda_file: UploadFile = File(..., description="会议要约文本文件"),
    recording_file: UploadFile = File(..., description="会议录音转写文本文件")
):
    """
    分析会议要约和录音转写内容，按标签分类
    """
    request_id = f"req_{int(time.time() * 1000)}"
    
    log_with_context(
        logger, "info",
        "开始处理文件上传分析请求",
        request_id=request_id,
        agenda_filename=agenda_file.filename,
        recording_filename=recording_file.filename,
        agenda_size=agenda_file.size,
        recording_size=recording_file.size
    )
    
    try:
        # 读取文件
        logger.info(f"[{request_id}] 开始读取上传文件")
        agenda_content = await file_service.read_uploaded_file(agenda_file)
        recording_content = await file_service.read_uploaded_file(recording_file)
        
        log_with_context(
            logger, "info",
            f"[{request_id}] 文件读取成功",
            agenda_length=len(agenda_content),
            recording_length=len(recording_content)
        )
        
        # 执行分析
        logger.info(f"[{request_id}] 开始执行标签分析")
        result = await analysis_service.analyze_meeting(agenda_content, recording_content)
        
        log_with_context(
            logger, "info",
            f"[{request_id}] 分析完成",
            categories_count=len(result),
            categories=[cat.title for cat in result]
        )
        
        # 确保返回标准JSON格式（使用双引号）
        return JSONResponse(
            content=[cat.dict() for cat in result],
            media_type="application/json"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        log_with_context(
            logger, "error",
            f"[{request_id}] 分析请求失败",
            error=str(e),
            traceback=traceback.format_exc()
        )
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze_from_temp")
async def analyze_meeting_from_temp(request: AnalysisRequest):
    """
    从临时目录分析会议文件（用于测试）
    """
    request_id = f"req_{int(time.time() * 1000)}"

    log_with_context(
        logger, "info",
        "开始处理临时文件分析请求",
        request_id=request_id,
        agenda_filename=request.agenda_filename,
        recording_filename=request.recording_filename
    )

    try:
        # 从temp目录读取文件
        logger.info(f"[{request_id}] 从temp目录读取文件")
        agenda_content = await file_service.read_temp_file(request.agenda_filename)
        recording_content = await file_service.read_temp_file(request.recording_filename)

        log_with_context(
            logger, "info",
            f"[{request_id}] 文件读取成功",
            agenda_length=len(agenda_content),
            recording_length=len(recording_content)
        )
        
        # 执行分析
        logger.info(f"[{request_id}] 开始执行标签分析")
        result = await analysis_service.analyze_meeting(agenda_content, recording_content)
        
        log_with_context(
            logger, "info",
            f"[{request_id}] 分析完成",
            categories_count=len(result),
            categories=[cat.title for cat in result]
        )
        
        # 上传到Box（如果Box服务可用）
        if box_service and box_service.is_available:
            logger.info(f"[{request_id}] 开始上传文件到Box")
            
            # 准备temp文件路径
            temp_files = {
                'agenda': f"{settings.temp_directory}/{request.agenda_filename}",
                'recording': f"{settings.temp_directory}/{request.recording_filename}"
            }
            
            # 如果有transcript文件，也添加进去
            if hasattr(request, 'transcript_filename') and request.transcript_filename:
                temp_files['transcript'] = f"{settings.temp_directory}/{request.transcript_filename}"
            
            # 执行Box上传
            box_result = await box_service.upload_analysis_results(
                analysis_results=result,
                temp_files=temp_files,
                request_id=request_id
            )
            
            # 根据上传结果返回响应
            if box_result['status'] == 'success':
                log_with_context(
                    logger, "info",
                    f"[{request_id}] Box上传成功",
                    folder_name=box_result.get('folder_name', ''),
                    files_count=len(box_result.get('files', []))
                )
                return "success"
            else:
                error_msg = box_result.get('error', 'Unknown error')
                log_with_context(
                    logger, "error",
                    f"[{request_id}] Box上传失败",
                    error=error_msg
                )
                return f"Box upload failed: {error_msg}"
        else:
            logger.warning(f"[{request_id}] Box服务不可用，跳过文件上传")
            return "success (Box upload skipped - service unavailable)"
        
    except HTTPException:
        raise
    except Exception as e:
        log_with_context(
            logger, "error",
            f"[{request_id}] 分析请求失败",
            error=str(e),
            traceback=traceback.format_exc()
        )
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """健康检查端点"""
    logger.debug("执行健康检查")
    
    # 检查各个服务状态
    health_status = {
        "status": "healthy",
        "services": {
            "file_service": "ok",
            "llm_service": "ok" if llm_service.get_available_providers() else "no_providers",
            "analysis_service": "ok"
        },
        "llm_providers": llm_service.get_available_providers()
    }
    
    if not health_status["llm_providers"]:
        logger.warning("健康检查警告: 没有可用的LLM提供商")
    
    return health_status

if __name__ == "__main__":
    logger.info("启动会议分析API服务")
    logger.info(f"配置: LLM提供商={settings.default_llm_provider}, 模型={settings.gemini_model if settings.default_llm_provider == 'gemini' else settings.openai_model}")
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        log_config={
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S"
                },
            },
            "handlers": {
                "default": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": "INFO",
                "handlers": ["default"],
            },
        }
    )