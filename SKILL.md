---
name: video-subtitle-translator
description: 给本地视频或 X 等视频链接制作全片字幕，默认中英双语，也可只做中文字幕。保留原声，可交付带字幕视频、独立 SRT 和用户选择保留的原视频。用于“翻译这个视频”“加中文字幕”“翻译视频，顺便下载原片”等请求。
---

# 视频译字幕

## 按用户说法选择交付

| 用户说法 | 交付 |
| --- | --- |
| “翻译这个视频”“中英双语” | 上中文、下英文的单个 MP4 + 双语 SRT |
| “加中文字幕”“只要中文版” | 中文硬字幕 MP4 + 中文 SRT |
| “中文版和双语版各一份” | 两个版本各自的 MP4 和 SRT |
| “只要字幕文件” | 双语 SRT；指定语言时按要求生成 |
| “也下载原视频”“保留原片” | 在上述交付中另存一份无新增字幕的原片，保留来源文件的格式 |
| “只下载原视频” | 链接只获取并交付原片；本地输入直接给出原文件路径 |

视频输入可来自本地或在线链接。默认做中英双语字幕，原片只作处理素材。用户可以在同一句话指定字幕语言和原片去留；“不留原片”只适用于本次创建的临时副本。用户自己的文件始终留在原处。

## 获取素材和时间轴

从目标工作区运行下面的示例，将 `skill_dir` 设为当前加载的 `SKILL.md` 所在目录。使用装有相关依赖的 Python 3 环境，若依赖位于工作区的 `.venv`，先运行 `. .venv/bin/activate`。用临时目录保存下载、音频和转写草稿。本地视频直接用其绝对路径作为 `source`。

```sh
work="$(mktemp -d "${TMPDIR:-/tmp}/video-subtitles.XXXXXXXX")"
```

对在线链接，使用 yt-dlp 下载画面和原声，并读取合并后的真实路径。将 `url` 设为用户给出的链接。遇到一条帖子含多个视频时，按链接中的视频序号核对素材。若平台要求登录或链接失效，可改用用户提供的本地文件。

```sh
yt-dlp --ignore-config --no-playlist --abort-on-unavailable-fragments \
  -P "$work" -o 'source-%(id)s.%(ext)s' \
  --print-to-file after_move:filepath "$work/source-path.txt" -- "$url"
```

下载列表只有一行时，用 `source="$(cat "$work/source-path.txt")"` 设置素材路径。若用户只要原片，将选中的文件按实际扩展名保存到交付目录，核验后即可结束。

用 ffprobe 核对目标视频的时长、画面、音轨和字幕轨。优先复用与该剪辑和音轨匹配的原语言字幕，包括用户给的 SRT、内嵌字幕或平台字幕；检查片首、片中、片尾是否对应。没有可用字幕时，用本机的 whisper.cpp 转写原声。将 `WHISPER_MODEL` 设为已下载的 whisper.cpp 多语言模型文件的绝对路径。已知口语语言时把 `auto` 换成对应语言，如英语 `en`。示例使用第一条音轨；多音轨时按实际原声选择。

```sh
ffmpeg -nostdin -v error -i "$source" -map 0:a:0 -vn -ac 1 -ar 16000 \
  -c:a pcm_s16le "$work/speech.wav"
whisper-cli -m "$WHISPER_MODEL" \
  -l auto -f "$work/speech.wav" -oj -of "$work/speech"
```

## 翻译和导出

由 Codex 对照原语言字幕或 `speech.json` 中的 `transcription[].text` 翻译和校对。Whisper 的 `offsets.from/to` 单位为毫秒。按完整语意分条，保留说话人的语气、否定、数字和人名，检查自动转写在静音处的重复。合并或拆句后按实际语音重定时。双语版的英文取自英文原声或经核对的英文翻译；中文原声直接校正中文，再译英文。

把结果写成 UTF-8 JSON 数组，每条包含整数毫秒和所选语言的文本。中文模式只需 `zh`，双语另需 `en`。可在文本中用换行控制断句，尤其是竖屏或较长的双语句子。

```json
[{"start_ms":120,"end_ms":2350,"zh":"咱们从这里开始。","en":"Let's start here."}]
```

以视频标题命名新的交付目录，例如 `视频翻译/<标题>`。若同名目录已有文件，选用新的版本目录。用工作区 Python 运行随技能附带的脚本，按用户选择传参。

```sh
python3 "$skill_dir/scripts/export_subtitles.py" \
  "$source" "$work/reviewed.json" "$output"
```

- 默认模式 `dual` 为中英同屏，`--mode zh` 为纯中文，`--mode both` 同时导出两版。
- 仅需字幕时加 `--srt-only`。仅在用户选择另存原片时加 `--keep-original`。
- 如已选择其他原声音轨，用 `--audio-track N` 指定与转写一致的音轨序号，从 0 开始。
- 脚本校验时间轴并生成 UTF-8 SRT。压制时自动选择带 `subtitles` 滤镜的 FFmpeg，也会检查当前 Python 环境中可选的 `imageio-ffmpeg`。渲染环境需要有可显示中文的字体，例如思源黑体。
- 对成片核对时长和原声音轨，抽看有语音的片首、片中和片尾。检查中文字体、双语行序和时间同步；字幕太长时调整断句再导出。只交付 SRT 时同样对照时间轴检查。
- 回复中链接到用户选择的文件。成功核验后清理本次创建的临时目录，保留用户的输入和交付文件。
