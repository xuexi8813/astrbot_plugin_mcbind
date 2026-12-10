import json


def read_json(file_path):
    """从文件读取 JSON 并返回 Python 对象"""
    with open(file_path, encoding="utf-8") as f:
        return json.load(f)


def write_json(file_path, data):
    """将 Python 对象写入 JSON 文件"""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
