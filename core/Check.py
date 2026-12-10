import re

import aiohttp
from mcstatus import JavaServer

from astrbot.api import logger


def _motd_text_from_raw(raw) -> str:
    """从 Minecraft MOTD 原始组件中提取纯文本。

    to_plain() 无法解析翻译时，改用翻译键。

    Args:
        raw: 原始 MOTD 组件或组件列表。

    Returns:
        提取出的文本。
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


def _format_status(
    motd: str, online: int | None, max_players: int | None, names: list[str | None]
) -> str:
    """格式化服务器人数和返回的玩家昵称。

    Args:
        motd: 纯文本服务器描述。
        online: 当前在线人数，未提供时为 None。
        max_players: 服务器人数上限，未提供时为 None。
        names: 玩家样本中的昵称，可能包含匿名占位。

    Returns:
        发给用户的服务器状态文本。
    """
    online_text = "?" if online is None else str(online)
    max_text = "?" if max_players is None else str(max_players)
    lines = [f"描述:{motd}", f"在线人数:{online_text}/{max_text}"]

    visible_names = []
    for name in names:
        name = (name or "").strip()
        if name and name != "Anonymous Player":
            visible_names.append(name)

    if visible_names:
        lines.append(f"在线人员:{', '.join(visible_names)}")

    # 服务器可能只返回部分在线玩家，只有匿名或空昵称条目计入隐藏人数。
    hidden_count = len(names) - len(visible_names)
    if hidden_count:
        lines.append(f"昵称隐藏人员: {hidden_count}")
    return "\n".join(lines)


async def mcstatuscheck(serve: str) -> str | None:
    """直连查询 Java 版服务器状态。

    Args:
        serve: 服务器地址，可包含端口。

    Returns:
        格式化后的服务器状态，失败时返回 None。
    """
    try:
        server = await JavaServer.async_lookup(serve, timeout=3)
        status = await server.async_status(tries=2)
        players = status.players
        motd_text = status.motd.to_plain().strip()
        if not motd_text:
            motd_text = _motd_text_from_raw(status.motd.raw).strip()
        return _format_status(
            motd_text,
            players.online,
            players.max,
            [p.name for p in players.sample or []],
        )
    except Exception as exc:
        logger.info("直连查询 Minecraft 服务器状态失败：%s", exc)
        return None


async def mcsrvstat(serve: str) -> str | None:
    """通过 mcsrvstat.us API 查询服务器状态。

    Args:
        serve: 服务器地址，可包含端口。

    Returns:
        格式化后的服务器状态，离线或查询失败时返回 None。
    """
    url = f"https://api.mcsrvstat.us/3/{serve}"
    timeout = aiohttp.ClientTimeout(total=5)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()

        if not data.get("online"):
            return None

        players = data.get("players") or {}
        motd = data.get("motd") or {}
        motd_raw = motd.get("raw") if isinstance(motd, dict) else motd
        if isinstance(motd_raw, list):
            motd_text = "\n".join(str(line) for line in motd_raw)
        else:
            motd_text = str(motd_raw or "")
        motd_text = re.sub(r"§.", "", motd_text).strip()

        return _format_status(
            motd_text,
            players.get("online"),
            players.get("max"),
            [p.get("name") for p in players.get("list") or []],
        )
    except Exception as exc:
        logger.info("通过 mcsrvstat.us 查询服务器状态失败：%s", exc)
        return None
