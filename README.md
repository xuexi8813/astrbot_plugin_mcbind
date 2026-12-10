# astrbot_plugin_mcbind

AstrBot 的 Minecraft 服务器查询与群绑定管理插件。

为每个群绑定自己的 MC 服务器,之后群里发一条指令即可查询服务器在线状态,无需再手动输入地址。

## 功能

- **服务器状态查询**:优先使用 mcstatus 库直连查询,失败时自动回退 mcsrvstat.us API
- **按群绑定**:每个群独立维护自己的服务器列表,互不影响
- **多服务器支持**:一个群可绑定多台服务器,`/服` 会并发查询并汇总结果
- **异步查询**:全程异步不阻塞 Bot,带超时控制,离线服务器不会拖慢整体响应
- **玩家列表展示**:显示当前在线人数和人数上限，并分别列出可见昵称、统计隐藏昵称的条目

## 指令

### 服务器查询

| 指令 | 说明 |
| --- | --- |
| `/服` | 查询当前群绑定的全部服务器 |
| `/服 <ip>` | 查询指定服务器,如 `/服 mc.example.com:25565` |

查询结果示例:

```text
名字: 我的服务器
描述:A Minecraft Server
在线人数:3/20
在线人员:Steve
昵称隐藏人员: 2
```

仅有匿名条目时省略 `在线人员`。隐藏人数只统计服务器返回的匿名条目，未返回名单时只显示人数。人数上限缺失时显示 `?`。

### 绑定管理

| 指令 | 说明 |
| --- | --- |
| `/绑定管理 绑定 <名称> <ip>` | 为当前群绑定一台服务器 |
| `/绑定管理 解除绑定 [名称]` | 解除指定服务器;不填名称则清空当前群全部绑定 |
| `/绑定管理 更改名称 <序号> <新名称>` | 按序号修改已绑定服务器的名称 |
| `/绑定管理 查看绑定` | 列出当前群已绑定的服务器(带序号) |
> 序号即"查看绑定"列表中显示的编号,从 1 开始。

## 技术栈

| 组件 | 说明 |
| --- | --- |
| [AstrBot](https://github.com/AstrBotDevs/AstrBot) | 插件框架,基于 `Star` 基类 + `@register` / `@filter` 装饰器注册指令 |
| [mcstatus](https://github.com/py-mine/mcstatus) | MC 服务器状态查询库,使用异步 API(`async_lookup` / `async_status`) |
| [aiohttp](https://github.com/aio-libs/aiohttp) | 异步 HTTP 客户端,调用 mcsrvstat.us API 作为查询回退(5 秒超时) |
| asyncio | `asyncio.gather` 并发查询多台服务器,总耗时约等于最慢的一台 |

### 实现要点

- **查询链路**:mcstatus 直连(重试 2 次)→ 失败回退 mcsrvstat.us API → 都失败返回"查询失败"
- **MOTD 解析**:兼容 `text` / `translate` / 嵌套 `extra` 等 JSON 文本组件格式;`translate` 类型在缺少语言文件时自动从 raw 结构兜底提取
- **玩家列表**:将 `Anonymous Player` 等匿名占位条目计入 `昵称隐藏人员`
- **数据隔离**:所有绑定操作以群号(session ID)为键读写,各群数据互不影响

## 文件结构

```text
astrbot_plugin_mcbind/
├── main.py            # 插件入口,注册所有指令(/服、绑定管理等)
├── metadata.yaml      # 插件元数据(名称、版本、作者、仓库地址)
├── requirements.txt   # Python 依赖(mcstatus)
├── conf_schema.json   # 配置项声明(当前无配置项)
├── __init__.py        # 包标识
└── core/              # 核心逻辑
    ├── __init__.py
    ├── Check.py       # 服务器状态查询(mcstatus 直连 + mcsrvstat API 回退)
    ├── MyPlugin.py    # JSON 读写
    └── fwqguanli.py   # ServeList 绑定管理(绑定/解绑/改名/查询)
```

运行时数据(自动生成,不随插件分发):

```text
data/plugin_data/astrbot_plugin_mcbind/
└── ServeList.json     # 各群绑定数据
```

## 数据存储

绑定数据保存在 `data/plugin_data/astrbot_plugin_mcbind/ServeList.json`,按群号独立存储,结构如下:

```json
[
  {
    "id": "群号或会话 ID",
    "servers": [
      { "name": "服务器名称", "ip": "地址:端口" }
    ]
  }
]
```

## 安装

在 AstrBot WebUI 的插件市场或其他安装入口,通过仓库地址安装:

```text
https://github.com/xuexi8813/astrbot_plugin_mcbind
```

依赖 `mcstatus`(会随插件自动安装)。

## 相关链接

- [AstrBot](https://github.com/AstrBotDevs/AstrBot)
- [AstrBot 插件开发文档](https://docs.astrbot.app/dev/star/plugin-new.html)
