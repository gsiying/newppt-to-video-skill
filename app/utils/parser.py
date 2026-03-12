"""
PPT 解析模块
用于从 PowerPoint 文件中提取文字内容作为配音脚本
"""

import io
from typing import List, Dict, Optional
from pptx import Presentation
from pptx.text.text import TextFrame


class PPTParser:
    """PPT 文件解析器"""

    def __init__(self, file_content: bytes):
        """
        初始化解析器

        Args:
            file_content: PPT 文件的二进制内容
        """
        self.file_content = file_content
        self.presentation = None

    def parse(self) -> List[Dict[str, any]]:
        """
        解析 PPT 文件，提取每一页的文字内容

        Returns:
            List of dict, 每个元素包含:
            - page: 页码 (从 1 开始)
            - text: 配音文字内容
            - title: 页面标题 (如果有)
            - prompt: 用于生成视频的提示词
        """
        # 将字节内容转换为文件对象
        file_obj = io.BytesIO(self.file_content)
        self.presentation = Presentation(file_obj)

        slides_data = []
        total_slides = len(self.presentation.slides)

        for page_num, slide in enumerate(self.presentation.slides, start=1):
            slide_data = self._extract_slide_content(slide, page_num)
            slides_data.append(slide_data)

        return slides_data

    def _extract_slide_content(self, slide, page_num: int) -> Dict[str, any]:
        """
        提取单页幻灯片的内容

        Args:
            slide: pptx slide 对象
            page_num: 页码

        Returns:
            包含页面数据的字典
        """
        # 1. 优先提取备注内容
        notes_text = self._extract_notes(slide)

        # 2. 如果没有备注，提取正文内容
        body_text = self._extract_body_text(slide)

        # 3. 提取标题
        title = self._extract_title(slide)

        # 4. 确定最终使用的文字内容
        # 优先使用备注，如果没有备注则使用正文
        final_text = notes_text if notes_text.strip() else body_text

        # 5. 生成视频提示词
        prompt = self._generate_video_prompt(title, final_text, page_num)

        return {
            "page": page_num,
            "text": final_text.strip(),
            "title": title,
            "prompt": prompt,
            "text_length": len(final_text)
        }

    def _extract_notes(self, slide) -> str:
        """提取演讲者备注"""
        try:
            if slide.has_notes_slide:
                notes_frame = slide.notes_slide.notes_text_frame
                if notes_frame.text:
                    return notes_frame.text.strip()
        except Exception:
            pass
        return ""

    def _extract_body_text(self, slide) -> str:
        """提取幻灯片正文内容"""
        text_parts = []

        for shape in slide.shapes:
            # 跳过标题形状
            if shape.is_placeholder and shape.placeholder_format.type == 1:  # TITLE
                continue

            if hasattr(shape, "text_frame") and shape.text_frame:
                text_frame = shape.text_frame
                if text_frame.text:
                    text_parts.append(text_frame.text.strip())

        return "\n".join(text_parts)

    def _extract_title(self, slide) -> str:
        """提取幻灯片标题"""
        # 尝试从标题形状获取
        for shape in slide.shapes:
            if shape.is_placeholder and shape.placeholder_format.type == 1:  # TITLE
                if hasattr(shape, "text_frame") and shape.text_frame:
                    return shape.text_frame.text.strip()

        # 尝试从第一个文本框获取（通常是大标题）
        for shape in slide.shapes:
            if hasattr(shape, "text_frame") and shape.text_frame:
                text = shape.text_frame.text.strip()
                if text and len(text) < 100:  # 假设标题不会太长
                    return text

        return ""

    def _generate_video_prompt(self, title: str, text: str, page_num: int) -> str:
        """
        根据页面内容生成视频生成的提示词

        Args:
            title: 页面标题
            text: 页面文字内容
            page_num: 页码

        Returns:
            用于视频生成的英文提示词
        """
        # 基于内容生成提示词
        prompt_parts = []

        if title:
            prompt_parts.append(f"Presentation slide about: {title}")

        # 分析内容类型并添加场景描述
        text_lower = text.lower()

        if any(keyword in text_lower for keyword in ["数据", "chart", "graph", "增长", "下降", "统计"]):
            prompt_parts.append("Showing data charts and statistics on a professional presentation screen")

        if any(keyword in text_lower for keyword in ["产品", "product", "服务", "service", "功能"]):
            prompt_parts.append("Professional product demonstration")

        if any(keyword in text_lower for keyword in ["公司", "company", "企业", "about"]):
            prompt_parts.append("Corporate business presentation")

        if any(keyword in text_lower for keyword in ["感谢", "thank", "结束", "conclusion"]):
            prompt_parts.append("Closing slide with thank you message")

        if not prompt_parts:
            prompt_parts.append("Professional business presentation slide")

        # 添加通用描述
        prompt_parts.append("High quality presentation background, clean and modern design")

        prompt = ", ".join(prompt_parts)
        return prompt

    def get_total_pages(self) -> int:
        """获取总页数"""
        if self.presentation:
            return len(self.presentation.slides)
        return 0


def parse_ppt(file_content: bytes) -> List[Dict[str, any]]:
    """
    解析 PPT 文件的便捷函数

    Args:
        file_content: PPT 文件的二进制内容

    Returns:
        包含所有页面数据的列表
    """
    parser = PPTParser(file_content)
    return parser.parse()
