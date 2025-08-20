import os

# 基础路径设置
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')
DATA_DIR = os.path.join(BASE_DIR, 'data')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# 创建必要的目录
for directory in [DOWNLOADS_DIR, DATA_DIR, LOGS_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# 数据库路径
DATABASE_PATH = os.path.join(DATA_DIR, 'links.db')

# 日志配置
LOG_LEVEL = 'INFO'
LOG_FORMAT = '{time:YYYY-MM-DD HH:mm:ss} | {level} | {module}:{function}:{line} - {message}'
LOG_FILE = os.path.join(LOGS_DIR, 'app.log')

# 下载设置
CHUNK_SIZE = 8192
DOWNLOAD_TIMEOUT = 30
MAX_RETRIES = 3

# 浏览器设置
BROWSER_HEADLESS = False
WAIT_TIMEOUT = 10000  # 毫秒
SCROLL_WAIT_TIME = 5000  # 毫秒

# 默认URL
DEFAULT_URL = "https://suno.com/@smallben002?page=songs"