"""
PPT 转视频后端服务
FastAPI 主应用程序
"""

import os
import io
import base64
import uuid
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from app.utils.parser import parse_ppt
from app.services.minimax_client import create_client, VoiceGender


# 配置
API_KEY = os.environ.get("MINIMAX_API_KEY", "")
GROUP_ID = os.environ.get("MINIMAX_GROUP_ID", "")
USE_MOCK = not bool(API_KEY)  # 如果没有 API 密钥，使用模拟客户端

# 创建 FastAPI 应用
app = FastAPI(
    title="PPT 转视频服务",
    description="将 PowerPoint 演示文稿转换为带 AI 配音的 MP4 视频",
    version="1.0.0"
)


# 请求模型
class ConversionRequest(BaseModel):
    """转换请求"""
    voice: str = "female"  # male / female
    language: str = "zh"  # zh / en
    duration_per_slide: int = 10  # 每页视频时长（秒）


class SlideProcessResult(BaseModel):
    """单页处理结果"""
    page: int
    text: str
    title: Optional[str]
    audio_url: Optional[str]
    video_url: Optional[str]
    duration: int
    success: bool
    error: Optional[str] = None


class ConversionResponse(BaseModel):
    """转换响应"""
    task_id: str
    status: str
    total_slides: int
    slides: List[SlideProcessResult]
    output_video_url: Optional[str] = None


@app.get("/")
async def root():
    """根路径 - 健康检查"""
    return {
        "service": "PPT 转视频服务",
        "version": "1.0.0",
        "status": "running",
        "mode": "mock" if USE_MOCK else "production"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/convert", response_model=ConversionResponse)
async def convert_ppt(
    file: UploadFile = File(..., description="PPT 文件"),
    voice: str = Form("female", description="语音: male/female"),
    language: str = Form("zh", description="语言: zh/en"),
    duration_per_slide: int = Form(10, description="每页视频时长（秒）")
):
    """
    转换 PPT 文件为视频

    Args:
        file: PPT 文件
        voice: 语音类型 (male/female)
        language: 语言 (zh/en)
        duration_per_slide: 每页视频时长

    Returns:
        转换结果
    """
    # 生成任务 ID
    task_id = f"task_{uuid.uuid4().hex[:12]}"

    # 验证文件类型
    if not file.filename.endswith((".pptx", ".ppt")):
        raise HTTPException(
            status_code=400,
            detail="只支持 .pptx 或 .ppt 格式的文件"
        )

    try:
        # 1. 读取文件内容
        file_content = await file.read()

        # 2. 解析 PPT
        slides_data = parse_ppt(file_content)

        if not slides_data:
            raise HTTPException(
                status_code=400,
                detail="无法解析 PPT 文件或文件为空"
            )

        # 3. 创建 MiniMax 客户端
        client = create_client(API_KEY, GROUP_ID, USE_MOCK)

        # 4. 确定语音配置
        voice_map = {
            ("female", "zh"): "female-shaonv",
            ("male", "zh"): "male-qn-qingse",
            ("female", "en"): "female-yujie",
            ("male", "en"): "male-qn-jingying"
        }
        voice_id = voice_map.get((voice, language), "female-shaonv")

        # 5. 处理每一页
        results = []
        for slide in slides_data:
            # 生成语音和视频
            process_result = client.process_slide(
                text=slide["text"],
                prompt=slide["prompt"],
                voice=voice_id,
                language=language,
                duration=duration_per_slide
            )

            results.append(SlideProcessResult(
                page=slide["page"],
                text=slide["text"],
                title=slide.get("title"),
                audio_url=process_result.get("audio_url"),
                video_url=process_result.get("video_url"),
                duration=process_result.get("duration", duration_per_slide),
                success=process_result.get("success", False),
                error=process_result.get("error")
            ))

        # 6. 构建响应
        # 在实际应用中，这里会合成最终的视频
        # 由于我们使用的是分段视频，返回视频列表
        successful_slides = [r for r in results if r.success]

        response = ConversionResponse(
            task_id=task_id,
            status="completed" if successful_slides else "failed",
            total_slides=len(slides_data),
            slides=results,
            output_video_url=f"/download/{task_id}/final.mp4" if successful_slides else None
        )

        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"处理失败: {str(e)}"
        )


@app.post("/convert/simple")
async def convert_ppt_simple(
    file: UploadFile = File(..., description="PPT 文件"),
    voice: str = Form("female"),
    language: str = Form("zh")
):
    """
    简化的转换接口

    使用默认设置转换 PPT
    """
    return await convert_ppt(
        file=file,
        voice=voice,
        language=language,
        duration_per_slide=10
    )


@app.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """
    获取任务状态

    Args:
        task_id: 任务 ID

    Returns:
        任务状态
    """
    # 在实际应用中，这里会查询数据库获取真实状态
    return {
        "task_id": task_id,
        "status": "completed",
        "message": "任务已完成"
    }


@app.get("/download/{task_id}/{filename}")
async def download_video(task_id: str, filename: str):
    """
    下载生成的视频

    Args:
        task_id: 任务 ID
        filename: 文件名

    Returns:
        视频文件流
    """
    # 在实际应用中，这里会返回真实的视频文件
    # 这里返回模拟数据
    raise HTTPException(
        status_code=404,
        detail="视频文件不存在（演示模式）"
    )


# 错误处理器
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": f"服务器内部错误: {str(exc)}"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
