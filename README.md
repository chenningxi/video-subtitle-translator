# 视频译字幕

一个为本地视频或在线链接制作字幕的 Codex 技能。默认保留原声，导出中文在上、英文在下的双语 MP4，并附带可编辑的 SRT 字幕文件。

## 安装到工作区

在目标工作区打开 Codex，发送这句话即可安装。

> 请把 https://github.com/chenningxi/video-subtitle-translator 安装到当前工作区的 `.agents/skills/`。

也可以在目标工作区的根目录运行以下命令，然后开启新的 Codex 对话。

```sh
git clone https://github.com/chenningxi/video-subtitle-translator.git .agents/skills/video-subtitle-translator
```

## 使用

把视频链接或本地文件交给 Codex，说明要什么版本。

| 你可以这样说 | 交付内容 |
| --- | --- |
| 用视频译字幕处理这个视频 | 双语视频和双语 SRT |
| 给这个视频加中文字幕 | 中文字幕视频和中文 SRT |
| 只要双语字幕文件 | 双语 SRT |
| 做中英双语，顺便保留原片 | 双语视频、双语 SRT 和原视频 |
| 只下载原视频 | 原视频 |

## 运行环境

Codex 负责翻译和校对。导出字幕需要 Python 3 和 ffprobe，压制视频还需要支持 `subtitles` 滤镜和 H.264 编码的 FFmpeg，以及可显示中文的字体。

在线链接通过 yt-dlp 获取。视频缺少可用字幕时，用 whisper.cpp 的 `whisper-cli` 在本地转写原声。将 `WHISPER_MODEL` 设为已下载的多语言模型文件路径。完整流程见[技能说明](SKILL.md)。

项目采用 [MIT 许可证](LICENSE)。
