import asyncio

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.core.star.star_tools import StarTools

from .core import Check
from .core.fwqguanli import ServeList


@register("astrbot_plugin_mcbind", "xuexi8813", "mc服务器查询", "1.0.0")
class mcbindPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self.data_dir = StarTools.get_data_dir("astrbot_plugin_mcbind")
        self.serve_list = ServeList(self.data_dir)

    async def initialize(self):
        """插件初始化，实例化后自动调用。"""

    @filter.command("服")
    async def mcfwq(self, event: AstrMessageEvent, ip: str = None):
        """服 [ip](可选，不填为查询绑定服务器)"""
        if ip is not None:
            date = await self.check(ip)
            yield event.plain_result(date)
            return
        date = await self.qqm_check(event)
        logger.info(date)
        yield event.plain_result(date)

    @filter.command_group("绑定管理")
    def mcbangding(self):
        pass

    @mcbangding.command("绑定")
    async def fwqbangding(self, event: AstrMessageEvent, name: str, ip: str):
        """<名称> <ip>"""
        group_id = event.message_obj.session_id
        msg = self.serve_list.bind_server(group_id, name, ip)
        yield event.plain_result(msg)

    @mcbangding.command("解除绑定")
    async def no_fwqbangding(self, event: AstrMessageEvent, name: str | None = None):
        """[名称]（不填则清空全部）"""
        group_id = event.message_obj.session_id
        msg = self.serve_list.unbind_server(group_id, name)
        yield event.plain_result(msg)

    @mcbangding.command("更改名称")
    async def rename_fwq(self, event: AstrMessageEvent, index: int, new_name: str):
        """<序号> <新名称>"""
        group_id = event.message_obj.session_id
        msg = self.serve_list.rename_server(group_id, index, new_name)
        yield event.plain_result(msg)

    @mcbangding.command("查看绑定")
    async def CheckBinding(self, event: AstrMessageEvent):
        """"""
        group_id = event.message_obj.session_id
        servers = self.serve_list.get_servers(group_id)
        if not servers:
            yield event.plain_result("当前群没有绑定任何服务器")
            return

        lines = []
        for idx, server in enumerate(servers, start=1):
            name = server.get("name", "未命名")
            ip = server.get("ip", "未知 IP")
            lines.append(f"{idx}. {name} - {ip}")

        yield event.plain_result("\n".join(lines))

    async def qqm_check(self, event: AstrMessageEvent):
        """查询当前群绑定的全部服务器，多台之间空一行。

        Args:
            event: 消息事件对象。

        Returns:
            汇总后的查询结果；没有绑定时返回提示文本。
        """
        group_id = event.message_obj.session_id
        servers = self.serve_list.get_servers(group_id)
        if not servers:
            return "无绑定服务器"

        # 并发查询，总耗时约等于最慢的一台
        statuses = await asyncio.gather(
            *(self.check(server.get("ip", "")) for server in servers)
        )

        blocks: list[str] = []
        for server, status in zip(servers, statuses):
            name = "名字: " + server.get("name", "未命名")
            blocks.append(f"{name}\n{status}")

        return "\n\n".join(blocks)

    async def check(self, serve: str):
        """查询单个服务器状态，mcstatus 失败时回退 mcsrvstat。

        Args:
            serve: 服务器地址（含端口）。

        Returns:
            状态文本；两个接口都失败时返回"查询失败"。
        """
        news = await Check.mcstatuscheck(serve)
        if news is None:
            news = await Check.mcsrvstat(serve)
        if news is None:
            news = "查询失败"
        return news

    async def terminate(self):
        """插件卸载前的清理逻辑（当前无需处理）。"""
