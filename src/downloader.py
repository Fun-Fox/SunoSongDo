import os
import requests
from urllib.parse import urlparse
from config.settings import DOWNLOADS_DIR, CHUNK_SIZE, DOWNLOAD_TIMEOUT, MAX_RETRIES
from src.utils import save_song_link, generate_filename


class SongDownloader:
    def __init__(self, username=None):
        self.username = username
        # 如果提供了用户名，则在下载目录下创建以用户名命名的子目录
        if self.username:
            self.download_dir = os.path.join(DOWNLOADS_DIR, self.username)
        else:
            self.download_dir = DOWNLOADS_DIR
            
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)

    def download_song(self, url, index=None):
        """
        下载单个歌曲
        """
        # 检查文件是否已存在
        filename = generate_filename(url, index)
        filepath = os.path.join(self.download_dir, filename)
        
        if os.path.exists(filepath):
            print(f"文件已存在: {filename}")
            save_song_link(url, filename, 'downloaded')
            return filepath
            
        # 下载文件
        for attempt in range(MAX_RETRIES):
            try:
                print(f"正在下载: {url}")
                response = requests.get(url, stream=True, timeout=DOWNLOAD_TIMEOUT)
                response.raise_for_status()
                
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                        if chunk:
                            f.write(chunk)
                
                print(f"已保存为: {filepath}")
                save_song_link(url, filename, 'downloaded')
                return filepath
                
            except Exception as e:
                print(f"下载失败 (尝试 {attempt + 1}/{MAX_RETRIES}): {str(e)}")
                if attempt == MAX_RETRIES - 1:
                    save_song_link(url, filename, 'failed')
                    raise e
        
        return None

    def download_songs(self, urls):
        """
        批量下载歌曲
        """
        downloaded_files = []
        
        for i, url in enumerate(urls, 1):
            try:
                filepath = self.download_song(url, i)
                if filepath:
                    downloaded_files.append(filepath)
            except Exception as e:
                print(f"下载歌曲失败 {url}: {str(e)}")
                continue
                
        return downloaded_files