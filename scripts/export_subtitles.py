"""Export reviewed, time-aligned Chinese or bilingual captions and an optional original."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LABELS = {"zh": "中文字幕", "dual": "中英双语字幕"}
MAC_FONT = Path("/System/Library/Fonts/STHeiti Medium.ttc")


def probe(path):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ])
    return json.loads(data)


def timestamp(ms):
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def subtitles(cues, mode, duration):
    if not isinstance(cues, list) or not cues:
        raise ValueError("字幕列表为空或格式不正确")
    previous = 0
    blocks = []
    for i, cue in enumerate(cues, 1):
        a, b = cue["start_ms"], cue["end_ms"]
        if type(a) is not int or type(b) is not int or not previous <= a < b <= duration:
            raise ValueError(f"第 {i} 条字幕的时间重叠、越界或格式不正确")
        previous = b
        lines = []
        for lang in (("zh", "en") if mode == "dual" else ("zh",)):
            value = cue.get(lang)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"第 {i} 条缺少 {lang} 字幕")
            lines.extend(line.strip() for line in value.splitlines() if line.strip())
        blocks.append(f"{i}\n{timestamp(a)} --> {timestamp(b)}\n" + "\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def renderer():
    candidates = [shutil.which("ffmpeg")]
    try:
        import imageio_ffmpeg
        candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
    except ImportError:
        pass
    for candidate in filter(None, candidates):
        filters = subprocess.check_output([candidate, "-hide_banner", "-filters"], text=True)
        if any(line.split()[1:2] == ["subtitles"] for line in filters.splitlines()):
            return candidate
    raise ValueError("需要带 subtitles 滤镜的 FFmpeg。请检查系统 FFmpeg 或当前 Python 环境中的 imageio-ffmpeg。")


def burn(binary, source, srt, target, audio_track, audio_codec):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        shutil.copyfile(srt, work / "subs.srt")
        style = "FontSize=13,MarginV=12,MarginL=10,MarginR=10,Outline=1,Shadow=0"
        font_dir = ""
        if MAC_FONT.exists():
            (work / "fonts").mkdir()
            (work / "fonts" / "heiti.ttc").symlink_to(MAC_FONT)
            style += ",FontName=Heiti SC"
            font_dir = ":fontsdir=fonts"
        filters = f"pad=ceil(iw/2)*2:ceil(ih/2)*2,subtitles=subs.srt{font_dir}:force_style='{style}'"
        audio = ["-c:a", "copy"] if audio_codec == "aac" else ["-c:a", "aac", "-b:a", "192k"]
        subprocess.run([
            binary, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
            "-i", str(source), "-map", "0:V:0", "-map", f"0:a:{audio_track}?",
            "-vf", filters, "-c:v", "libx264", "-crf", "18", "-preset", "fast",
            "-pix_fmt", "yuv420p", "-fps_mode", "vfr", *audio, "-movflags", "+faststart",
            str(target)
        ], cwd=work, check=True)


def export(args):
    source, output = args.source.resolve(), args.output.resolve()
    if output.exists():
        raise ValueError(f"请选择新的交付目录，已有路径 {output}")
    info = probe(source)
    if not any(s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
               for s in info["streams"]):
        raise ValueError("输入文件中没有视频轨")
    duration = round(float(info["format"]["duration"]) * 1000)
    audio_streams = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if args.audio_track < 0 or args.audio_track >= max(1, len(audio_streams)):
        raise ValueError("所选音轨不存在")
    audio_codec = audio_streams[args.audio_track]["codec_name"] if audio_streams else None
    cues = json.loads(args.cues.read_text(encoding="utf-8-sig"))
    modes = LABELS if args.mode == "both" else [args.mode]
    texts = {mode: subtitles(cues, mode, duration) for mode in modes}
    binary = None if args.srt_only else renderer()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        bundle = Path(staging) / "ready"
        bundle.mkdir()
        for mode, text in texts.items():
            srt = bundle / (LABELS[mode] + ".srt")
            srt.write_text(text, encoding="utf-8-sig")
            if binary:
                burn(binary, source, srt, srt.with_suffix(".mp4"), args.audio_track, audio_codec)
        if args.keep_original:
            shutil.copy2(source, bundle / ("原视频" + source.suffix))
        bundle.rename(output)
    for path in sorted(output.iterdir()):
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("cues", type=Path)
    parser.add_argument("output", type=Path, help="新的交付目录")
    parser.add_argument("--mode", choices=["zh", "dual", "both"], default="dual", help="默认中英双语")
    parser.add_argument("--srt-only", action="store_true")
    parser.add_argument("--keep-original", action="store_true")
    parser.add_argument("--audio-track", type=int, default=0, help="与转写一致的音轨序号，从 0 开始")
    try:
        export(parser.parse_args())
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"导出失败：{exc}")
