import os
import asyncio
import subprocess
import sys
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger, AstrBotConfig
import astrbot.api.message_components as Comp

BASE_URL = "https://www.sex.com"

def _install_deps():
    subprocess.check_call([sys.executable, "-m", "pip", "install", "sex_api", "Pillow", "-q"])

@register("sexcom", "vmoranv", "Sex.com 图片获取插件", "1.0.0")
class SexComPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self.client = None
        self.cache_dir = os.path.join(os.path.dirname(__file__), "cache")
        
    async def initialize(self):
        os.makedirs(self.cache_dir, exist_ok=True)
        try:
            from sex_api import Client
        except ImportError:
            logger.info("正在安装 sex_api 依赖...")
            _install_deps()
            from sex_api import Client
        self.client = Client()
        proxy = self.config.get("proxy", "")
        if proxy:
            self.client.core.config.proxies = {"http": proxy, "https": proxy}

    def _get_blur(self):
        blur = self.config.get("blur_level", 0)
        return int(blur) if blur else 0

    def _blur_image(self, path: str) -> str:
        blur = self._get_blur()
        if blur <= 0:
            return path
        from PIL import Image, ImageFilter
        img = Image.open(path)
        img = img.filter(ImageFilter.GaussianBlur(radius=blur))
        img.save(path)
        return path

    def _clean_cache(self):
        for f in os.listdir(self.cache_dir):
            try:
                os.remove(os.path.join(self.cache_dir, f))
            except:
                pass

    @filter.command("sexcom_pin")
    async def get_pin(self, event: AstrMessageEvent, pin_id: str = ""):
        """获取 Pin 图片（仅支持图片/GIF，不支持视频）\u200E"""
        if not pin_id:
            yield event.plain_result("请提供 Pin ID（仅支持图片/GIF，不支持视频）\u200E")
            return
        self._clean_cache()
        try:
            url = f"{BASE_URL}/pin/{pin_id}"
            pin = self.client.get_pin(url)
            name = pin.name
            tags = list(pin.tags.names)
            date = pin.publish_date
            embed_url = pin.embed_url
            
            if not embed_url or "pinporn" not in embed_url:
                yield event.plain_result("此内容不支持下载（可能是视频）\u200E")
                return
            
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(None, pin.download, self.cache_dir)
            
            if success:
                files = os.listdir(self.cache_dir)
                if files:
                    img_path = os.path.join(self.cache_dir, files[0])
                    img_path = self._blur_image(img_path)
                    tag_str = ", ".join(tags[0]) if tags else "无"
                    yield event.chain_result([
                        Comp.Plain(f"📌 {name}\n📅 {date}\n🏷️ {tag_str}\u200E"),
                        Comp.Image.fromFileSystem(img_path)
                    ])
                else:
                    yield event.plain_result("下载失败\u200E")
            else:
                yield event.plain_result("下载失败\u200E")
        except Exception as e:
            err_msg = str(e)
            if "Response" in err_msg or "NotSupported" in err_msg:
                yield event.plain_result("此 Pin 不支持下载（可能是视频或无效ID）\u200E")
            else:
                logger.error(f"获取 Pin 失败: {e}")
                yield event.plain_result(f"获取失败: {e}\u200E")

    @filter.command("sexcom_pininfo")
    async def get_pin_info(self, event: AstrMessageEvent, pin_id: str = ""):
        """获取 Pin 信息\u200E"""
        if not pin_id:
            yield event.plain_result("请提供 Pin ID\u200E")
            return
        try:
            url = f"{BASE_URL}/pin/{pin_id}"
            pin = self.client.get_pin(url)
            name = pin.name
            tags = list(pin.tags.names)
            date = pin.publish_date
            comments = pin.get_comments
            tag_str = ", ".join(tags[0]) if tags else "无"
            yield event.plain_result(f"📌 {name}\n📅 {date}\n🏷️ {tag_str}\n💬 评论数: {comments.comment_count}\u200E")
        except Exception as e:
            logger.error(f"获取 Pin 信息失败: {e}")
            yield event.plain_result(f"获取失败: {e}\u200E")

    @filter.command("sexcom_board")
    async def get_board(self, event: AstrMessageEvent, board_path: str = ""):
        """获取 Board 信息\u200E"""
        if not board_path:
            yield event.plain_result("请提供 Board 路径 (如 user/boardname)\u200E")
            return
        try:
            url = f"{BASE_URL}/{board_path}"
            board = self.client.get_board(url)
            yield event.plain_result(f"📋 Board\n👥 关注: {board.get_follower_count}\n📌 Pin数: {board.get_pin_count}\n📄 页数: {board.total_pages_count}\u200E")
        except Exception as e:
            logger.error(f"获取 Board 失败: {e}")
            yield event.plain_result(f"获取失败: {e}\u200E")

    @filter.command("sexcom_user")
    async def get_user(self, event: AstrMessageEvent, username: str = ""):
        """获取用户信息\u200E"""
        if not username:
            yield event.plain_result("请提供用户名\u200E")
            return
        try:
            url = f"{BASE_URL}/user/{username}"
            user = self.client.get_user(url)
            yield event.plain_result(f"👤 {user.username}\n📝 {user.description}\n📋 Boards: {user.count_boards}\n📌 Pins: {user.count_pins}\n🔄 Repins: {user.count_repins}\n❤️ Likes: {user.amount_liked_pins}\n👀 Following: {user.count_following}\u200E")
        except Exception as e:
            logger.error(f"获取用户失败: {e}")
            yield event.plain_result(f"获取失败: {e}\u200E")

    @filter.command("sexcom_search")
    async def search_pins(self, event: AstrMessageEvent):
        """搜索 Pins\u200E"""
        parts = event.message_str.split(maxsplit=1)
        keyword = parts[1] if len(parts) > 1 else ""
        if not keyword:
            yield event.plain_result("请提供搜索关键词\u200E")
            return
        self._clean_cache()
        try:
            from sex_api.modules.searching_filters import Relevance, Mode
            results = list(self.client.search(keyword, sort_relevance=Relevance.popular, mode=Mode.pics, pages=2))
            if not results:
                yield event.plain_result("未找到结果\u200E")
                return
            pin = results[0]
            name = pin.name
            
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(None, pin.download, self.cache_dir)
            
            if success:
                files = os.listdir(self.cache_dir)
                if files:
                    img_path = os.path.join(self.cache_dir, files[0])
                    img_path = self._blur_image(img_path)
                    yield event.chain_result([
                        Comp.Plain(f"🔍 搜索: {keyword}\n📌 {name}\n共找到约 {len(results)} 个结果\u200E"),
                        Comp.Image.fromFileSystem(img_path)
                    ])
                else:
                    yield event.plain_result(f"🔍 搜索: {keyword}\n共找到约 {len(results)} 个结果\u200E")
            else:
                yield event.plain_result(f"🔍 搜索: {keyword}\n共找到约 {len(results)} 个结果\u200E")
        except Exception as e:
            logger.error(f"搜索失败: {e}")
            yield event.plain_result(f"搜索失败: {e}\u200E")

    @filter.command("sexcom_searchgif")
    async def search_gifs(self, event: AstrMessageEvent):
        """搜索 GIFs\u200E"""
        parts = event.message_str.split(maxsplit=1)
        keyword = parts[1] if len(parts) > 1 else ""
        if not keyword:
            yield event.plain_result("请提供搜索关键词\u200E")
            return
        self._clean_cache()
        try:
            from sex_api.modules.searching_filters import Relevance, Mode
            results = list(self.client.search(keyword, sort_relevance=Relevance.popular, mode=Mode.gifs, pages=2))
            if not results:
                yield event.plain_result("未找到结果\u200E")
                return
            pin = results[0]
            name = pin.name
            
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(None, pin.download, self.cache_dir)
            
            if success:
                files = os.listdir(self.cache_dir)
                if files:
                    img_path = os.path.join(self.cache_dir, files[0])
                    yield event.chain_result([
                        Comp.Plain(f"🔍 搜索GIF: {keyword}\n📌 {name}\n共找到约 {len(results)} 个结果\u200E"),
                        Comp.Image.fromFileSystem(img_path)
                    ])
                else:
                    yield event.plain_result(f"🔍 搜索GIF: {keyword}\n共找到约 {len(results)} 个结果\u200E")
            else:
                yield event.plain_result(f"🔍 搜索GIF: {keyword}\n共找到约 {len(results)} 个结果\u200E")
        except Exception as e:
            logger.error(f"搜索GIF失败: {e}")
            yield event.plain_result(f"搜索失败: {e}\u200E")

    async def terminate(self):
        self._clean_cache()
