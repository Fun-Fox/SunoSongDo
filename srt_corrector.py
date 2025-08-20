import os
import json
import requests
import logging
from typing import Optional
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(level=logging.INFO)

# 修复日志颜色问题 - INFO级别日志应该显示为默认颜色而不是红色
logging.addLevelName(logging.WARNING, "\033[1;33m%s\033[1;0m" % logging.getLevelName(logging.WARNING))
logging.addLevelName(logging.ERROR, "\033[1;31m%s\033[1;0m" % logging.getLevelName(logging.ERROR))
logging.addLevelName(logging.CRITICAL, "\033[1;41m%s\033[1;0m" % logging.getLevelName(logging.CRITICAL))

logger = logging.getLogger(__name__)
load_dotenv()

class SRTErrorsCorrector:
    """使用硅基流动THUDM/GLM-4.1V-9B-Thinking语言模型对SRT文件进行纠错"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化纠错器
        
        Args:
            api_key: 硅基流动平台的API密钥，如果不提供则从环境变量获取
        """
        self.api_key = api_key or os.getenv("SILICONFLOW_API_KEY")
        if not self.api_key:
            raise ValueError("缺少API密钥，请设置SILICONFLOW_API_KEY环境变量或在初始化时提供api_key参数")
        
        self.api_url = "https://api.siliconflow.cn/v1/chat/completions"
        self.model = "THUDM/glm-4-9b-chat"  # 使用GLM-4-9B-Chat模型进行文本纠错
        logger.info("SRT纠错器初始化完成")
        
    def read_lyrics(self, txt_file_path: str) -> str:
        """
        读取歌词文件内容
        
        Args:
            txt_file_path: 歌词txt文件路径
            
        Returns:
            歌词内容
        """
        if not os.path.exists(txt_file_path):
            raise FileNotFoundError(f"歌词文件不存在: {txt_file_path}")
            
        with open(txt_file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            logger.info(f"成功读取歌词文件: {txt_file_path}")
            return content
            
    def read_srt(self, srt_file_path: str) -> str:
        """
        读取SRT文件内容
        
        Args:
            srt_file_path: SRT文件路径
            
        Returns:
            SRT文件内容
        """
        if not os.path.exists(srt_file_path):
            raise FileNotFoundError(f"SRT文件不存在: {srt_file_path}")
            
        with open(srt_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            logger.info(f"成功读取SRT文件: {srt_file_path}")
            return content
            
    def correct_srt_with_lyrics(self, lyrics: str, srt_content: str) -> str:
        """
        使用GLM模型结合歌词对SRT内容进行纠错
        
        Args:
            lyrics: 歌词内容
            srt_content: SRT文件内容
            
        Returns:
            纠错后的SRT内容
        """
        logger.info("开始使用GLM模型进行SRT纠错...")
        
        prompt = f"""
请根据提供的歌词对SRT字幕内容进行纠错。请仔细比对歌词和SRT内容，修正识别错误的词语以及时间。 以SRT格式输出

歌词内容：
{lyrics}

SRT字幕内容：
{srt_content}

请返回纠错后的SRT内容，保持原有的时间轴和格式，仅修改文字内容。
""".strip()
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 4096
        }
        
        logger.info("正在调用硅基流动API...")
        response = requests.post(self.api_url, headers=headers, data=json.dumps(payload))
        
        if response.status_code == 200:
            result = response.json()
            corrected_content = result["choices"][0]["message"]["content"].strip()
            logger.info("SRT纠错完成")
            return corrected_content
        else:
            error_msg = f"调用硅基流动API失败: {response.status_code} - {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
            
    def process_srt_file(self, txt_file_path: str, srt_file_path: str):
        """
        处理SRT文件纠错的完整流程
        
        Args:
            txt_file_path: 歌词txt文件路径
            srt_file_path: 原始SRT文件路径
        """
        logger.info(f"开始处理SRT文件纠错: {srt_file_path}")
        
        # 读取歌词和SRT内容
        lyrics = self.read_lyrics(txt_file_path)
        srt_content = self.read_srt(srt_file_path)
        
        # 使用GLM模型进行纠错
        corrected_srt = self.correct_srt_with_lyrics(lyrics, srt_content)
        
        # 创建纠错后文件的输出目录
        corrected_dir = os.path.join(os.path.dirname(srt_file_path), "corrected")
        os.makedirs(corrected_dir, exist_ok=True)
        
        # 生成纠错后文件的路径
        srt_filename = os.path.basename(srt_file_path)
        output_path = os.path.join(corrected_dir, srt_filename)
        
        # 保存纠错后的SRT文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(corrected_srt)
            
        logger.info(f"✅ SRT文件纠错完成: {output_path}")
        return output_path


def match_txt_to_audio_files():
    """
    匹配music目录下的txt文件和audio目录下的mp3文件
    根据文件名（不包括扩展名）进行匹配
    """
    logger.info("开始匹配歌词文件和音频文件...")
    
    # 获取项目根目录
    root_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 获取music目录下的所有txt文件
    music_dir = os.path.join(root_dir, "music")
    txt_files = {}
    if os.path.exists(music_dir):
        for file in os.listdir(music_dir):
            if file.endswith(".txt"):
                name_without_ext = os.path.splitext(file)[0]
                txt_files[name_without_ext] = os.path.join(music_dir, file)
    
    # 获取audio目录下的所有mp3文件
    audio_dir = os.path.join(root_dir, "audio")
    mp3_files = []
    if os.path.exists(audio_dir):
        for root, dirs, files in os.walk(audio_dir):
            for file in files:
                if file.endswith(".mp3"):
                    full_path = os.path.join(root, file)
                    name_without_ext = os.path.splitext(file)[0]
                    mp3_files.append((name_without_ext, full_path))
    
    # 匹配txt和mp3文件
    matched_files = []
    for name_without_ext, mp3_path in mp3_files:
        if name_without_ext in txt_files:
            # 根据mp3文件路径确定srt文件路径
            srt_path = os.path.splitext(mp3_path)[0] + ".srt"
            matched_files.append({
                "txt": txt_files[name_without_ext],
                "mp3": mp3_path,
                "srt": srt_path
            })
    
    logger.info(f"找到 {len(matched_files)} 个匹配的文件")
    return matched_files
