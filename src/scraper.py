import asyncio
from playwright.async_api import async_playwright
from config.settings import WAIT_TIMEOUT, SCROLL_WAIT_TIME, BROWSER_HEADLESS
from src.utils import is_song_downloaded
from loguru import logger


class SunoScraper:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.page = None

    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=BROWSER_HEADLESS)
        self.page = await self.browser.new_page()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def scrape_songs(self, url):
        """
        爬取页面上的所有歌曲链接
        """
        await self.page.goto(url)
        await self.page.wait_for_timeout(WAIT_TIMEOUT)
        
        song_links = []
        processed_urls = set()
        total_button_count = 0  # 用于跟踪按钮总数
        
        while True:
            # 查找所有的播放按钮
            play_buttons = await self.page.query_selector_all(
                "div.relative.mb-4.cursor-pointer > div.absolute.inset-0.z-20 > button"
            )
            
            if not play_buttons:
                break
                
            logger.info(f"找到 {len(play_buttons)} 个播放按钮")
            
            # 处理每个播放按钮
            for i, button in enumerate(play_buttons):
                # 只处理本轮新加载的按钮
                if i < total_button_count:
                    continue
                    
                try:
                    logger.info(f"正在处理第 {i+1} 个按钮")
                    # 获取按钮对应的歌曲元素
                    song_element = await button.query_selector("xpath=../..")
                    if not song_element:
                        continue
                        
                    # 点击播放按钮
                    await button.click()
                    await self.page.wait_for_timeout(WAIT_TIMEOUT)
                    
                    # 获取 audio 元素的 src 属性
                    audio_element = await self.page.query_selector("#active-audio-play")

                    if not audio_element:
                        continue
                        
                    song_url = await self.page.evaluate('(element) => element.src', audio_element)
                    logger.info(f"获取到歌曲链接: {song_url}")
                    
                    if not song_url or song_url in processed_urls:
                        logger.info(f"跳过重复或无效链接: {song_url}")
                        continue
                        
                    # 检查是否已下载
                    if is_song_downloaded(song_url):
                        logger.info(f"歌曲已下载，跳过: {song_url}")
                        continue
                        
                    processed_urls.add(song_url)
                    song_links.append(song_url)
                    logger.info(f"添加新歌曲链接: {song_url}")
                    
                except Exception as e:
                    logger.error(f"处理播放按钮时出错: {str(e)}")
                    continue
            
            # 更新按钮总数
            total_button_count = len(play_buttons)
            
            # 滚动页面，等待加载新的内容列表
            logger.info("滚动页面以加载更多内容...")
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await self.page.wait_for_timeout(SCROLL_WAIT_TIME)
            
            # 检查是否有新的内容加载
            new_play_buttons = await self.page.query_selector_all(
                "div.relative.mb-4.cursor-pointer > div.absolute.inset-0.z-20 > button"
            )
            
            logger.info(f"滚动后找到 {len(new_play_buttons)} 个播放按钮")
            
            if len(new_play_buttons) == len(play_buttons):
                logger.info("没有更多新内容加载，结束爬取")
                break
                
        logger.info(f"爬取完成，共找到 {len(song_links)} 个唯一歌曲链接")
        return song_links