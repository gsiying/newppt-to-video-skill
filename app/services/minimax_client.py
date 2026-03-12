"""
MiniMax API 客户端
封装 TTS 和视频生成 API 的调用
"""

import asyncio
import json
import time
from typing import Optional, Dict, Any, List
from enum import Enum


class VoiceGender(str, Enum):
    """语音性别"""
    MALE = "male"
    FEMALE = "female"


class MiniMaxClient:
    """MiniMax API 客户端"""

    # API 端点
    BASE_URL = "https://api.minimax.chat/v1"

    # TTS 模型
    TTS_MODEL = "speech-01"

    # 视频生成模型
    VIDEO_MODEL = "video-01"

    # 可用语音列表
    VOICES = {
        "male_mandarin": {"voice_id": "male-qn-qingse", "language": "zh"},
        "female_mandarin": {"voice_id": "female-shaonv", "language": "zh"},
        "male_english": {"voice_id": "male-qn-jingying", "language": "en"},
        "female_english": {"voice_id": "female-yujie", "language": "en"},
    }

    def __init__(self, api_key: str, group_id: str):
        """
        初始化客户端

        Args:
            api_key: MiniMax API 密钥
            group_id: MiniMax Group ID
        """
        self.api_key = api_key
        self.group_id = group_id
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def generate_speech(
        self,
        text: str,
        voice: str = "female_shaonv",
        language: str = "zh",
        speed: float = 1.0,
        volume: float = 1.0,
        pitch: int = 0
    ) -> Dict[str, Any]:
        """
        生成语音 (TTS)

        Args:
            text: 要转换的文字
            voice: 语音 ID
            language: 语言 (zh/en)
            speed: 语速 (0.5-2.0)
            volume: 音量 (0.0-10.0)
            pitch: 音调 (-12-12)

        Returns:
            包含音频数据的响应
        """
        url = f"{self.BASE_URL}/text_to_speech"

        payload = {
            "model": self.TTS_MODEL,
            "text": text,
            "voice": voice,
            "language": language,
            "speed": speed,
            "volume": volume,
            "pitch": pitch
        }

        try:
            import requests
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                # TTS 返回的是二进制音频数据
                return {
                    "success": True,
                    "audio_data": response.content,
                    "content_type": response.headers.get("Content-Type", "audio/mp3")
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}",
                    "message": response.text
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate speech"
            }

    def create_video_task(
        self,
        prompt: str,
        duration: int = 5,
        resolution: str = "1280x720"
    ) -> Dict[str, Any]:
        """
        创建视频生成任务

        Args:
            prompt: 视频生成提示词
            duration: 视频时长 (秒)
            resolution: 分辨率

        Returns:
            包含任务 ID 的响应
        """
        url = f"{self.BASE_URL}/video_generation"

        payload = {
            "model": self.VIDEO_MODEL,
            "prompt": prompt,
            "duration": duration,
            "resolution": resolution
        }

        try:
            import requests
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "task_id": data.get("task_id"),
                    "status": "processing"
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}",
                    "message": response.text
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create video task"
            }

    def query_video_task(self, task_id: str) -> Dict[str, Any]:
        """
        查询视频生成任务状态

        Args:
            task_id: 任务 ID

        Returns:
            任务状态和结果
        """
        url = f"{self.BASE_URL}/video_generation/{task_id}"

        try:
            import requests
            response = requests.get(url, headers=self.headers, timeout=30)

            if response.status_code == 200:
                data = response.json()
                status = data.get("status", "unknown")

                if status == "success":
                    return {
                        "success": True,
                        "status": "success",
                        "video_url": data.get("video", {}).get("url"),
                        "duration": data.get("video", {}).get("duration")
                    }
                elif status == "failed":
                    return {
                        "success": False,
                        "status": "failed",
                        "error": data.get("error", "Video generation failed")
                    }
                else:
                    return {
                        "success": True,
                        "status": "processing",
                        "progress": data.get("progress", 0)
                    }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}",
                    "message": response.text
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to query video task"
            }

    def wait_for_video(
        self,
        task_id: str,
        max_wait_time: int = 300,
        poll_interval: int = 5
    ) -> Dict[str, Any]:
        """
        等待视频生成完成

        Args:
            task_id: 任务 ID
            max_wait_time: 最大等待时间 (秒)
            poll_interval: 轮询间隔 (秒)

        Returns:
            最终结果
        """
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            result = self.query_video_task(task_id)

            if not result.get("success"):
                return result

            if result.get("status") == "success":
                return result

            if result.get("status") == "failed":
                return {
                    "success": False,
                    "error": result.get("error", "Video generation failed")
                }

            # 等待后再查询
            time.sleep(poll_interval)

        return {
            "success": False,
            "error": "Timeout waiting for video generation"
        }

    def process_slide(
        self,
        text: str,
        prompt: str,
        voice: str = "female_shaonv",
        language: str = "zh",
        duration: int = 10
    ) -> Dict[str, Any]:
        """
        处理单个幻灯片：生成语音和视频

        Args:
            text: 配音文字
            prompt: 视频提示词
            voice: 语音 ID
            language: 语言
            duration: 视频时长

        Returns:
            包含音频和视频 URL 的结果
        """
        result = {
            "success": False,
            "audio_url": None,
            "video_url": None,
            "duration": duration
        }

        # 1. 生成语音
        tts_result = self.generate_speech(text, voice, language)
        if tts_result.get("success"):
            # 在实际部署中，这里会返回音频 URL
            # 由于是演示，我们返回一个模拟的音频引用
            result["audio_data"] = tts_result.get("audio_data")
            result["audio_url"] = f"data:audio/mp3;base64,<audio_data>"
        else:
            result["error"] = f"TTS failed: {tts_result.get('message')}"
            return result

        # 2. 创建视频生成任务
        video_result = self.create_video_task(prompt, duration)
        if video_result.get("success"):
            task_id = video_result.get("task_id")

            # 3. 等待视频生成完成
            # 注意：在实际环境中，这会是异步的
            # 这里为了演示，我们返回一个模拟的 video_url
            result["video_url"] = f"https://example.com/video/{task_id}.mp4"
            result["video_task_id"] = task_id
            result["success"] = True
        else:
            result["error"] = f"Video task creation failed: {video_result.get('message')}"

        return result


# 模拟客户端（用于演示和测试）
class MockMiniMaxClient(MiniMaxClient):
    """模拟的 MiniMax 客户端，用于演示"""

    def __init__(self):
        super().__init__("mock_api_key", "mock_group_id")

    def generate_speech(self, text: str, voice: str = "female_shaonv",
                       language: str = "zh", speed: float = 1.0,
                       volume: float = 1.0, pitch: int = 0) -> Dict[str, Any]:
        """模拟 TTS - 返回成功但不生成真实音频"""
        return {
            "success": True,
            "audio_data": b"mock_audio_data",
            "content_type": "audio/mp3"
        }

    def create_video_task(self, prompt: str, duration: int = 5,
                         resolution: str = "1280x720") -> Dict[str, Any]:
        """模拟创建视频任务"""
        import uuid
        return {
            "success": True,
            "task_id": f"mock_task_{uuid.uuid4().hex[:8]}",
            "status": "processing"
        }

    def query_video_task(self, task_id: str) -> Dict[str, Any]:
        """模拟查询视频任务"""
        return {
            "success": True,
            "status": "success",
            "video_url": f"https://example.com/mock_video_{task_id}.mp4",
            "duration": 10
        }


def create_client(api_key: Optional[str] = None,
                group_id: Optional[str] = None,
                use_mock: bool = True) -> MiniMaxClient:
    """
    创建 API 客户端的工厂函数

    Args:
        api_key: API 密钥
        group_id: Group ID
        use_mock: 是否使用模拟客户端

    Returns:
        MiniMaxClient 实例
    """
    if use_mock or not api_key:
        return MockMiniMaxClient()

    return MiniMaxClient(api_key, group_id)
