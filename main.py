# ===Whisper 转录音频并生成 SRT===
import asyncio
import os
import glob
import logging

from asr import get_whisper_model, process_single_audio, generate_srt
from rpa import music_srt_to_image_start
from srt_corrector import SRTErrorsCorrector, match_txt_to_audio_files
from ui.app import download_songs

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# 修复日志颜色问题 - INFO级别日志应该显示为默认颜色而不是红色
logging.addLevelName(logging.WARNING, "\033[1;33m%s\033[1;0m" % logging.getLevelName(logging.WARNING))
logging.addLevelName(logging.ERROR, "\033[1;31m%s\033[1;0m" % logging.getLevelName(logging.ERROR))
logging.addLevelName(logging.CRITICAL, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.CRITICAL))

logger = logging.getLogger(__name__)


def get_output_srt_path(audio_path, audio_dir):
    """
    获取音频文件对应的SRT文件输出路径
    
    Args:
        audio_path: 音频文件路径
        audio_dir: 音频文件根目录
        
    Returns:
        SRT文件输出路径
    """
    # 生成输出目录（统一在output文件夹中）
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    # 生成 SRT 文件路径
    audio_filename = os.path.splitext(os.path.basename(audio_path))[0]
    output_srt_path = os.path.join(output_dir, f"{audio_filename}.srt")

    return output_srt_path


def process_audio_files():
    """处理所有音频文件的ASR转录"""
    # 创建 audio 目录（如果不存在）
    audio_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio")
    os.makedirs(audio_dir, exist_ok=True)
    logger.info(f"音频目录: {audio_dir}")

    # 获取所有 mp3 文件
    mp3_files = glob.glob(os.path.join(audio_dir, "*.mp3"))
    mp3_files.extend(glob.glob(os.path.join(audio_dir, "*/*.mp3")))  # 包括子目录

    if not mp3_files:
        logger.warning("🚨 在 audio 目录中未找到 MP3 文件")
        logger.info("请将 MP3 文件放入 audio 目录或其子目录中")
        return

    # 初始化 Whisper 模型
    logger.info("正在初始化 Whisper 模型...")
    whisper = get_whisper_model()

    processed_count = 0
    # 处理每个 MP3 文件
    for audio_path in mp3_files:
        logger.info(f"🔊 处理音频: {audio_path}")

        # 生成 SRT 文件路径
        output_srt_path = get_output_srt_path(audio_path, audio_dir)

        # 如果SRT文件已存在，则跳过转录
        if os.path.exists(output_srt_path):
            logger.info(f"⏭️ SRT文件已存在，跳过转录: {output_srt_path}")
            continue

        # 处理音频文件
        try:
            process_single_audio(whisper, audio_path, output_srt_path)
            processed_count += 1
        except Exception as e:
            logger.error(f"❌ 音频处理失败 {audio_path}: {e}")

    logger.info(f"🎉 完成处理 {processed_count} 个音频文件")


def correct_srt_files():
    """对已生成的SRT文件进行纠错"""
    logger.info("开始SRT文件纠错流程...")

    # 匹配txt歌词文件和音频文件
    try:
        matched_files = match_txt_to_audio_files()
        logger.info(f"找到 {len(matched_files)} 个匹配的文件")

        if matched_files:
            # 初始化纠错器
            # 注意：在实际使用中，应该从环境变量或配置文件中获取API密钥
            corrector = SRTErrorsCorrector()

            # 对每个匹配的文件进行纠错
            corrected_count = 0
            for file_info in matched_files:
                txt_path = file_info["txt"]
                srt_path = get_output_srt_path(file_info["mp3"], "audio")  # SRT文件在output目录中

                # 检查SRT文件是否存在
                if os.path.exists(srt_path):
                    logger.info(f"正在纠错: {srt_path}")
                    try:
                        corrector.process_srt_file(txt_path, srt_path)
                        corrected_count += 1
                    except Exception as e:
                        logger.error(f"❌ 纠错失败 {srt_path}: {e}")
                else:
                    logger.warning(f"⚠️ SRT文件不存在: {srt_path}")

            logger.info(f"✅ 完成 {corrected_count} 个SRT文件的纠错")
        else:
            logger.info("🎵 未找到匹配的歌词文件和音频文件")
    except Exception as e:
        logger.error(f"❌ 纠错过程出错: {e}")


root_dir = os.path.dirname(os.path.abspath(__file__))


def generate_images_from_srt():
    """
    第三步：根据srt文件让AI生成对应的图片
    
    Args:
        logger: 日志记录器
    """
    # 获取output目录下的所有srt文件
    output_dir = os.path.join(root_dir, "output")
    srt_files = glob.glob(os.path.join(output_dir, "*.srt"))

    # 获取匹配的文件信息，用于获取歌词内容
    matched_files = match_txt_to_audio_files()
    txt_file_map = {os.path.splitext(os.path.basename(item["mp3"]))[0]: item["txt"] for item in matched_files}

    for srt_file in srt_files:
        # 计算srt中有多少行字幕（直接读取最后一行的编号）
        image_nums = 0
        with open(srt_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # 从后往前找，找到最后一个数字行
            for i in range(len(lines) - 1, -1, -1):
                line = lines[i].strip()
                if line.isdigit():
                    image_nums = int(line)
                    break

        # 获取对应的歌词内容
        srt_filename = os.path.splitext(os.path.basename(srt_file))[0]
        lyrics_content = ""
        if srt_filename in txt_file_map:
            txt_file_path = txt_file_map[srt_filename]
            if os.path.exists(txt_file_path):
                with open(txt_file_path, 'r', encoding='utf-8') as f:
                    lyrics_content = f.read().strip()

        # 将歌词按行分割，以便在prompt中更好地展示
        lyrics_lines = lyrics_content.split('\n') if lyrics_content else []
        formatted_lyrics = '\n'.join([f"        {line}" for line in lyrics_lines])

        prompt = f"""
        [生图]麻烦根据歌词字幕，生成每条字幕对应的图片，有一条字幕只需要一张图片。
        总共需要生成{image_nums}张图片。 
        
        歌词字幕：
        {formatted_lyrics}
        """

        output_dir = os.path.join(root_dir, "images", srt_filename)
        asyncio.run(
            music_srt_to_image_start(logger, prompt, output_dir, image_nums, sleep_time=70000,
                                     enable_download_image=True)
        )


def main():
    # 创建日志目录
    log_dir = os.path.join(root_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)


    try:
        logger.info("开始执行主程序")

        # # 第一步：下载歌曲和歌词
        # download_songs(logger)

        # 第二步：语音识别生成srt字幕文件
        process_audio_files()

        # 第三步：对srt进行纠错
        correct_srt_files()

        # 第三步：srt纠错完成后，根据srt让AI生图
        generate_images_from_srt()

        logger.info("主程序执行完成")
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
        raise


if __name__ == "__main__":
    main()
