# 导入模块
import os
import pyJianYingDraft as draft
from pyJianYingDraft import IntroType, trange
import re

# ==================== 配置 ====================

# 定义素材路径
AUDIO_DIR = "audio"
OUTPUT_DIR = "output"
IMAGES_DIR = "images"

# 获取剪映草稿文件夹路径
JIANYING_DRAFT_FOLDER = os.path.join(
    os.getenv("LOCALAPPDATA"),
    "JianyingPro\\User Data\\Projects\\com.lveditor.draft"
)


# ==================== 辅助函数 ====================

def parse_srt(srt_path):
    """
    解析 SRT 文件，返回 [(start_time_str, end_time_str, text)]
    
    Args:
        srt_path (str): SRT文件路径
        
    Returns:
        list: 包含(开始时间, 结束时间, 文本)的元组列表
    """
    print(f"正在解析字幕文件: {srt_path}")
    segments = []
    with open(srt_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or line.isdigit():
            i += 1
            continue

        # 匹配时间行
        time_line = lines[i].strip()
        match = re.match(r'(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})', time_line)
        if match:
            start_time = match.group(1)
            end_time = match.group(2)
            i += 1
            # 下一行是文本
            text = lines[i].strip()
            i += 1
            segments.append((start_time, end_time, text))
        else:
            i += 1

    print(f"共解析到 {len(segments)} 条字幕")
    return segments


def time_to_seconds(time_str):
    """
    将 HH:MM:SS,mmm 格式转换为秒
    
    Args:
        time_str (str): 时间字符串
        
    Returns:
        float: 秒数
    """
    parts = time_str.split(',')
    time_part = parts[0]
    h, m, s = map(int, time_part.split(':'))
    ms = int(parts[1]) if len(parts) > 1 else 0
    return h * 3600 + m * 60 + s + ms / 1000


def get_image_files(images_dir):
    """
    获取图片文件列表
    
    Args:
        images_dir (str): 图片目录路径
        
    Returns:
        list: 排序后的PNG图片文件完整路径列表
    """
    if not os.path.exists(images_dir):
        print(f"图片目录不存在: {images_dir}")
        return []
        
    image_files = sorted([os.path.join(images_dir, f) for f in os.listdir(images_dir) if f.endswith(".png")])
    print(f"在目录 {images_dir} 中找到 {len(image_files)} 张图片")
    return image_files


def create_draft_from_song(audio_path, srt_path, image_files, draft_folder):
    """
    为单个歌曲创建剪映草稿
    
    Args:
        audio_path (str): 音频文件路径
        srt_path (str): 字幕文件路径
        image_files (list): 图片文件路径列表
        draft_folder (draft.DraftFolder): 草稿文件夹对象
    """
    # 获取文件名（不含扩展名）
    base_name = os.path.splitext(os.path.basename(audio_path))[0]
    print(f"开始处理歌曲: {base_name}")
    
    # 创建新的草稿
    print(f"创建草稿: {base_name}")
    script = draft_folder.create_draft(base_name, 1920, 1080)
    script.add_track(draft.TrackType.audio).add_track(draft.TrackType.video).add_track(draft.TrackType.text)

    # 添加音频轨道
    print(f"添加音频轨道: {audio_path}")
    audio_material = draft.AudioMaterial(audio_path)
    audio_segment = draft.AudioSegment(
        audio_material,
        draft.Timerange(0, audio_material.duration),
        volume=1.0
    )
    audio_segment.add_fade("1s", "0s")  # 淡入
    script.add_segment(audio_segment)

    # 解析 SRT 文件
    lyrics_segments = parse_srt(srt_path)
    
    # 按照 srt 中的顺序，依次添加图片片段
    print(f"开始添加 {len(lyrics_segments)} 个图片片段")
    for i, (start_time, end_time, text) in enumerate(lyrics_segments):
        if i >= len(image_files):
            print(f"警告: 图片数量不足，已处理 {i} 张图片")
            break

        img_path = image_files[i]
        img_material = draft.VideoMaterial(img_path)

        # 转换时间字符串为秒
        start_sec = time_to_seconds(start_time)
        end_sec = time_to_seconds(end_time)
        duration = end_sec - start_sec

        # 创建视频片段
        print(f"添加第 {i+1} 个图片片段: {img_path} (时间: {start_time} -> {end_time})")
        video_segment = draft.VideoSegment(
            img_material,
            trange(f"{start_sec}s", f"{duration}s")
        )
        script.add_segment(video_segment)

    # 保存草稿
    print(f"保存草稿: {base_name}")
    script.save()
    print(f"已保存草稿: {base_name}")


def main():
    """主函数"""
    print("开始批量创建剪映草稿...")
    
    # 检查目录是否存在
    if not os.path.exists(AUDIO_DIR):
        print(f"错误: 未找到音频目录: {os.path.abspath(AUDIO_DIR)}")
        return

    if not os.path.exists(OUTPUT_DIR):
        print(f"错误: 未找到字幕输出目录: {os.path.abspath(OUTPUT_DIR)}")
        return

    if not os.path.exists(IMAGES_DIR):
        print(f"错误: 未找到图片目录: {os.path.abspath(IMAGES_DIR)}")
        return

    print(f"音频目录: {os.path.abspath(AUDIO_DIR)}")
    print(f"字幕目录: {os.path.abspath(OUTPUT_DIR)}")
    print(f"图片目录: {os.path.abspath(IMAGES_DIR)}")
    print(f"剪映草稿目录: {JIANYING_DRAFT_FOLDER}")

    # 设置草稿文件夹
    draft_folder = draft.DraftFolder(JIANYING_DRAFT_FOLDER)

    # 遍历 audio 目录中的每个 mp3 文件
    audio_files = [f for f in os.listdir(AUDIO_DIR) if f.lower().endswith(".mp3")]
    print(f"找到 {len(audio_files)} 个音频文件")
    
    for mp3_file in audio_files:
        print(f"\n开始处理: {mp3_file}")
        
        # 获取文件路径
        base_name = os.path.splitext(mp3_file)[0]
        srt_path = os.path.join(OUTPUT_DIR, f"{base_name}.srt")
        audio_path = os.path.join(AUDIO_DIR, mp3_file)

        # 获取图片文件列表
        image_dir = os.path.join(IMAGES_DIR, f'{base_name}')
        image_files = get_image_files(image_dir)
        if not image_files:
            image_files = get_image_files(IMAGES_DIR)  # 回退到通用图片目录
            if not image_files:
                print("警告: 图片目录中未找到PNG文件")
                continue

        # 检查是否存在对应的 srt 文件
        if not os.path.exists(srt_path):
            print(f"跳过 {mp3_file}: 缺少对应的 .srt 文件")
            continue

        # 为歌曲创建草稿
        try:
            create_draft_from_song(audio_path, srt_path, image_files, draft_folder)
            print(f"完成处理: {mp3_file}\n")
        except Exception as e:
            print(f"处理 {mp3_file} 时出错: {e}")


# ==================== 程序入口 ====================
if __name__ == "__main__":
    main()
    print("所有任务处理完成")