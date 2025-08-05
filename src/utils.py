import os
import sqlite3
from urllib.parse import urlparse
from config.settings import DATABASE_PATH


def init_database():
    """
    初始化数据库，创建链接表
    """
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            filename TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()


def save_song_link(url, filename=None, status='pending'):
    """
    保存歌曲链接到数据库
    """
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT OR IGNORE INTO songs (url, filename, status)
            VALUES (?, ?, ?)
        ''', (url, filename, status))
        
        cursor.execute('''
            UPDATE songs 
            SET status = ?, filename = ?, updated_at = CURRENT_TIMESTAMP
            WHERE url = ?
        ''', (status, filename, url))
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_song_links(status=None):
    """
    获取歌曲链接列表
    """
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    if status:
        cursor.execute('SELECT url, filename, status FROM songs WHERE status = ?', (status,))
    else:
        cursor.execute('SELECT url, filename, status FROM songs')
    
    results = cursor.fetchall()
    conn.close()
    
    return [{'url': row[0], 'filename': row[1], 'status': row[2]} for row in results]


def is_song_downloaded(url):
    """
    检查歌曲是否已下载
    """
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT status FROM songs WHERE url = ?', (url,))
    result = cursor.fetchone()
    conn.close()
    
    return result and result[0] == 'downloaded'


def generate_filename(url, index=None):
    """
    从URL生成文件名
    """
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    
    # 如果没有文件名或不是.mp3扩展名，则生成一个
    if not filename or '.mp3' not in filename:
        filename = f"song_{index}.mp3" if index else "song.mp3"
    elif not filename.endswith('.mp3'):
        filename += '.mp3'
        
    return filename