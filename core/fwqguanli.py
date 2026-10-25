from pathlib import Path

from astrbot.api import logger

from .MyPlugin import read_json, write_json


class ServeList:
    """管理每个群绑定的服务器列表。

    Args:
        data_dir: 插件数据目录路径。
    """

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_list = self.data_dir / "ServeList.json"
        if not self.data_list.exists():
            write_json(self.data_list, [])

    def _load(self) -> list:
        """从 JSON 文件中加载所有绑定数据。

        Returns:
            绑定记录列表。
        """
        try:
            return read_json(self.data_list)
        except Exception as exc:
            logger.error(f"Failed to read ServeList.json: {exc}")
            return []

    def _save(self, data: list) -> None:
        """将绑定数据写回 JSON 文件。

        Args:
            data: 要保存的绑定记录列表。
        """
        write_json(self.data_list, data)

    def get_servers(self, id_: str) -> list:
        """获取指定群绑定的所有服务器。

        Args:
            id_: 群号或会话 ID。

        Returns:
            服务器信息字典列表，每项形如 {"name": ..., "ip": ...}。
        """
        data = self._load()
        record = next((item for item in data if item.get("id") == id_), None)
        if not record:
            return []
        return record.get("servers", [])

    def bind_server(self, id_: str, name: str, ip: str) -> str:
        """为指定群绑定一台服务器。

        Args:
            id_: 群号或会话 ID。
            name: 服务器名称。
            ip: 服务器地址（含端口）。

        Returns:
            给用户的结果提示信息。
        """
        data = self._load()

        record = next((item for item in data if item.get("id") == id_), None)
        if record is None:
            record = {"id": id_, "servers": []}
            data.append(record)

        servers = record.setdefault("servers", [])

        for server in servers:
            if server.get("ip") == ip:
                return f"该服务器已绑定: {name} ({ip})"

        servers.append({"name": name, "ip": ip})
        self._save(data)
        return f"已绑定服务器: {name} ({ip})"

    def unbind_server(self, id_: str, name: str | None = None) -> str:
        """为指定群解除服务器绑定。

        Args:
            id_: 群号或会话 ID。
            name: 要解除绑定的服务器名称；为 None 时清空该群全部绑定。

        Returns:
            给用户的结果提示信息。
        """
        data = self._load()
        record = next((item for item in data if item.get("id") == id_), None)
        if record is None:
            return "当前没有任何绑定记录"

        servers = record.get("servers", [])
        if not servers:
            return "当前没有任何绑定记录"

        if name is None:
            record["servers"] = []
            self._save(data)
            return "已清空该群的全部服务器绑定"

        new_servers = [s for s in servers if s.get("name") != name]
        if len(new_servers) == len(servers):
            return f"未找到要解除绑定的服务器: {name}"

        record["servers"] = new_servers
        self._save(data)
        return f"已解除绑定服务器: {name}"

    def rename_server(self, id_: str, index: int, new_name: str) -> str:
        """更改指定群某台已绑定服务器的名称。

        Args:
            id_: 群号或会话 ID。
            index: 服务器序号，从 1 开始，对应"查看绑定"中显示的编号。
            new_name: 新的服务器名称。

        Returns:
            给用户的结果提示信息。
        """
        data = self._load()
        record = next((item for item in data if item.get("id") == id_), None)
        if record is None:
            return "当前没有任何绑定记录"

        servers = record.get("servers", [])
        if not servers:
            return "当前没有任何绑定记录"

        # 序号从 1 开始，超出范围时提示当前数量
        if index < 1 or index > len(servers):
            return f"序号超出范围，当前共绑定 {len(servers)} 台服务器"

        old_name = servers[index - 1].get("name", "未命名")
        servers[index - 1]["name"] = new_name
        self._save(data)
        return f"已将 {old_name} 的名称更改为: {new_name}"
