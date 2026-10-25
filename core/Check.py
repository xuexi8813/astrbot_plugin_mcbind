import re

import aiohttp
from mcstatus import JavaServer

from astrbot.api import logger

from .MyPlugin import check_pingjie


def _motd_text_from_raw(raw) -> str:
    """从 Minecraft JSON 文本组件中递归提取纯文本。

    to_plain() 对 translate 类型组件会返回空字符串（缺少语言翻译文件），
    因此需要在 to_plain() 为空时从 raw 结构中兜底提取。

    Args:
        raw: MOTD 的原始 JSON 结构，可能是 str、dict 或 list。

    Returns:
        提取出的纯文本。
    """
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        return "".join(_motd_text_from_raw(item) for item in raw)
    if isinstance(raw, dict):
        if "text" in raw:
            return str(raw["text"]) + _motd_text_from_raw(raw.get("extra"))
        if "translate" in raw:
            return str(raw["translate"]) + _motd_text_from_raw(raw.get("extra"))
        return ""
    return str(raw)


def _format_players(names: list[str]) -> str:
    """把玩家名单格式化为展示文本，过滤匿名占位条目。

    部分服务器出于隐私或插件原因，返回的 sample 全是 UUID 为全零的
    "Anonymous Player" 条目，此时无法得知真实昵称，显示玩家数量代替。

    Args:
        names: 玩家昵称列表。

    Returns:
        逗号分隔的昵称；全部匿名时换行显示数量；列表为空时返回空字符串。
    """
    real_names = [n for n in names if n and n != "Anonymous Player"]
    if real_names:
        return ", ".join(real_names)
    if names:
        # 前导换行使 check_pingjie 渲染为"在线人员:"后另起一行
        return f"\n昵称隐藏人员: {len(names)}"
    return ""


async def mcstatuscheck(serve):
    """使用mcstatus库异步查询服务器。

    Args:
        serve: 服务器地址（含端口）。

    Returns:
        格式化的状态文本；查询失败时返回 None。
    """
    try:
        # 异步查询不阻塞事件循环；tries=2 在线服务器丢包时重试一次，离线服务器也不会等太久
        server = await JavaServer.async_lookup(serve, timeout=3)
        status = await server.async_status(tries=2)
        sample = status.players.sample
        players_str = _format_players([p.name for p in sample] if sample else [])
        # to_plain() 对 translate 类型 motd 会返回空，为空时从 raw 结构兜底提取
        motd_text = status.motd.to_plain().strip()
        if not motd_text:
            motd_text = _motd_text_from_raw(status.motd.raw).strip()
        return check_pingjie(motd_text, status.players.online, players_str)
    except Exception as e:
        logger.info(f"查询失败: {str(e)}")
        return None


async def mcsrvstat(serve):
    """使用mcsrvstat api异步查询服务器。

    Args:
        serve: 服务器地址（含端口）。

    Returns:
        格式化的状态文本；服务器离线或接口异常时返回 None。
    """
    url = f"https://api.mcsrvstat.us/3/{serve}"
    # 限制总耗时 5 秒，避免外部 API 卡住整个查询
    timeout = aiohttp.ClientTimeout(total=5)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
    except Exception as e:
        logger.info(f"mcsrvstat 请求异常: {str(e)}")
        return None

    if not data.get("online"):
        return None

    # 字段缺失时兜底为空 dict，避免 None.get 崩溃
    players = data.get("players") or {}
    motd = data.get("motd") or {}

    # API 返回的 raw 通常是带 § 颜色码的行列表，需要拼接并去掉颜色码
    motd_raw = motd.get("raw") if isinstance(motd, dict) else motd
    if isinstance(motd_raw, list):
        motd_text = "\n".join(str(line) for line in motd_raw)
    else:
        motd_text = str(motd_raw or "")
    motd_text = re.sub(r"§.", "", motd_text).strip()

    sample = players.get("list") or []
    players_str = _format_players([p.get("name", "") for p in sample])
    return check_pingjie(motd_text, players.get("online", "?"), players_str)
