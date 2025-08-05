import asyncio
import sys
import os
import re
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger
from config.settings import LOG_FILE, LOG_LEVEL, LOG_FORMAT, DEFAULT_URL
from src.scraper import SunoScraper
from src.downloader import SongDownloader
from src.utils import init_database

# 配置日志
logger.remove()
logger.add(sys.stderr, level=LOG_LEVEL)
logger.add(LOG_FILE, format=LOG_FORMAT, level=LOG_LEVEL, rotation="500 MB")


def extract_username_from_url(url):
    """
    从URL中提取用户名
    """
    match = re.search(r'https://suno\.com/@([^/?]+)', url)
    if match:
        return match.group(1)
    return None


async def main(url=DEFAULT_URL):
    """
    主函数
    """
    logger.info("开始执行歌曲下载任务")
    logger.info(f"目标URL: {url}")
    
    # 从URL中提取用户名
    username = extract_username_from_url(url)
    if username:
        logger.info(f"提取到用户名: {username}")
    else:
        logger.warning("未能从URL中提取用户名")
    
    # 初始化数据库
    init_database()
    logger.info("数据库初始化完成")
    
    try:
        # 爬取歌曲链接
        logger.info("开始爬取歌曲链接")
        async with SunoScraper() as scraper:
            song_urls = await scraper.scrape_songs(url)
        
        logger.info(f"共找到 {len(song_urls)} 个歌曲链接")
        
        if not song_urls:
            logger.warning("未找到任何歌曲链接")
            return
            
        # 下载歌曲
        logger.info("开始下载歌曲")
        downloader = SongDownloader(username)
        downloaded_files = downloader.download_songs(song_urls)
        
        logger.info(f"下载完成，共下载 {len(downloaded_files)} 个文件")
        
        # 输出结果
        for file in downloaded_files:
            print(file)
            
    except Exception as e:
        logger.error(f"执行过程中出现错误: {str(e)}")
        raise e


if __name__ == "__main__":
    # 可以通过命令行参数指定URL
    target_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    asyncio.run(main(target_url))