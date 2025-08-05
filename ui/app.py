import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gradio as gr
import asyncio
from src.main import main
from src.utils import get_song_links


def download_songs(url):
    """
    Gradio接口函数
    """
    try:
        # 使用异步方式运行主函数
        asyncio.run(main(url))
        
        # 获取下载结果
        downloaded_songs = get_song_links('downloaded')
        failed_songs = get_song_links('failed')
        
        result = f"下载完成！\n\n"
        result += f"成功下载: {len(downloaded_songs)} 个文件\n"
        result += f"下载失败: {len(failed_songs)} 个文件\n\n"
        
        if downloaded_songs:
            result += "已下载的文件:\n"
            for song in downloaded_songs:
                result += f"- {song['filename']}\n"
                
        if failed_songs:
            result += "\n下载失败的文件:\n"
            for song in failed_songs:
                result += f"- {song['url']}\n"
                
        return result
        
    except Exception as e:
        return f"下载过程中出现错误: {str(e)}"


def get_download_history():
    """
    获取下载历史
    """
    try:
        songs = get_song_links()
        if not songs:
            return "暂无下载历史"
            
        result = "下载历史:\n\n"
        status_emojis = {
            'downloaded': '✅',
            'failed': '❌',
            'pending': '⏳'
        }
        
        for song in songs:
            status_emoji = status_emojis.get(song['status'], '❓')
            result += f"{status_emoji} {song['filename'] or song['url']}\n"
            
        return result
        
    except Exception as e:
        return f"获取下载历史时出现错误: {str(e)}"


with gr.Blocks(title="Suno歌曲下载器") as demo:
    gr.Markdown("# 🎵 Suno歌曲下载器")
    gr.Markdown("从Suno.com下载歌曲的工具")
    
    with gr.Tab("下载"):
        with gr.Row():
            url_input = gr.Textbox(
                label="Suno页面URL",
                value="https://suno.com/@smallben002?page=songs",
                placeholder="请输入要下载歌曲的Suno页面URL"
            )
        with gr.Row():
            download_btn = gr.Button("开始下载", variant="primary")
        with gr.Row():
            output = gr.Textbox(label="下载结果", lines=10, interactive=False)
            
        download_btn.click(fn=download_songs, inputs=url_input, outputs=output)
    
    with gr.Tab("历史记录"):
        with gr.Row():
            refresh_btn = gr.Button("刷新历史记录")
        with gr.Row():
            history_output = gr.Textbox(label="下载历史", lines=15, interactive=False)
            
        refresh_btn.click(fn=get_download_history, inputs=None, outputs=history_output)
        
    gr.Markdown("---")
    gr.Markdown("© 2024 Suno歌曲下载器 | 更多信息请查看 README.md")


if __name__ == "__main__":
    demo.launch()