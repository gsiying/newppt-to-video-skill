# PPT 转视频 Skill - 云端完整版

将 PowerPoint 演示文稿转换为带 AI 配音的 MP4 视频。

## 功能特性

- **PPT 解析**：自动提取幻灯片文字内容（优先备注，次选正文）
- **AI 配音**：使用 MiniMax TTS API 生成自然语音
- **视频生成**：使用 MiniMax Video API 创建视频画面
- **云端处理**：无需安装 FFmpeg、LibreOffice 等本地工具

## 技术架构

```
ppt-to-video/
├── app/
│   ├── main.py              # FastAPI 主程序
│   ├── services/
│   │   └── minimax_client.py # MiniMax API 客户端
│   └── utils/
│       └── parser.py         # PPT 解析模块
├── requirements.txt          # Python 依赖
└── skill.json               # Skill 配置文件
```

## 安装

```bash
# 1. 克隆仓库
git clone https://github.com/gsiying/ppt-to-video-skill.git
cd ppt-to-video-skill

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
export MINIMAX_API_KEY="your_api_key"
export MINIMAX_GROUP_ID="your_group_id"

# 4. 启动服务
python -m app.main
```

## API 接口

### POST /convert

转换 PPT 文件为视频

**请求参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| file | File | PPT 文件 |
| voice | String | 语音：male/female |
| language | String | 语言：zh/en |
| duration_per_slide | Int | 每页视频时长（秒） |

**响应示例：**

```json
{
  "task_id": "task_abc123",
  "status": "completed",
  "total_slides": 10,
  "slides": [
    {
      "page": 1,
      "text": "欢迎参加本次产品发布会...",
      "title": "欢迎",
      "audio_url": "https://...",
      "video_url": "https://...",
      "duration": 10,
      "success": true
    }
  ]
}
```

## 在 MaxClaw 中使用

1. 将代码上传到 GitHub 仓库
2. 在 MaxClaw 中加载此 Skill
3. 设置环境变量 `MINIMAX_API_KEY` 和 `MINIMAX_GROUP_ID`
4. 通过对话调用：

```
"把这个 PPT 转为视频"
"用女声把这份 PPT 转为带配音的视频"
```

## 配置选项

| 参数 | 默认值 | 说明 |
|------|--------|------|
| voice | female | 配音语音 |
| language | zh | 语言 |
| duration_per_slide | 10 | 每页时长（秒） |

## 依赖

- fastapi >= 0.109.0
- uvicorn >= 0.27.0
- python-pptx >= 0.6.23
- requests >= 2.31.0

## 许可证

MIT License
