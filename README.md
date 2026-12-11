# Skills

适用于 Codex 的开源技能合集。每个技能独立放在 `skills/<技能名>/`，可以按需安装。

| 技能 | 用途 |
| --- | --- |
| [视频译字幕](skills/video-subtitle-translator/SKILL.md) | 为视频链接或本地文件制作字幕。默认导出中英双语视频和 SRT，也支持纯中文、仅字幕和另存原片。 |

## 安装到工作区

在目标工作区打开 Codex，发送下面这句话：

> 请把 https://github.com/chenningxi/skills/tree/main/skills/video-subtitle-translator 安装到当前工作区的 `.agents/skills/`。

也可以手动将仓库中的 `skills/video-subtitle-translator/` 整个目录复制到目标工作区的 `.agents/skills/`。安装后在该工作区开启新对话，即可按名称调用技能。

## 使用视频译字幕

给 Codex 一条视频链接或一个本地文件，然后说明要交付的内容。例如：

> 用视频译字幕处理这个视频，保留原片。
>
> 给这个视频做中英双语字幕，只要 SRT。

Codex 负责翻译和校对。导出脚本使用 Python 3 和 ffprobe，压制视频还需要带 `subtitles` 滤镜和 H.264 编码器的 FFmpeg，以及支持中文的字体。处理在线链接时需要 yt-dlp。素材没有可用字幕时，使用 whisper.cpp 的 `whisper-cli` 和本地多语言模型转写，设置 `WHISPER_MODEL` 为模型文件的路径。具体命令见[技能说明](skills/video-subtitle-translator/SKILL.md)。

## 添加技能

在 `skills/` 下新建一个以技能名命名的目录，写入 `SKILL.md`，再把技能加入上表。脚本和其他资源跟随各自的技能存放。

本仓库采用 [MIT 许可证](LICENSE)。
