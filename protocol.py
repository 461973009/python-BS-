"""
网络协议定义 - 局域网五子棋
消息格式: JSON
"""
import json

# 消息类型
MSG_JOIN = "join"          # 玩家加入
MSG_MOVE = "move"          # 落子消息
MSG_START = "start"        # 游戏开始
MSG_WIN = "win"            # 获胜通知
MSG_LOSE = "lose"          # 失败通知
MSG_DRAW = "draw"          # 平局
MSG_RESET = "reset"        # 重新开始
MSG_WAIT = "wait"          # 等待对手
MSG_FULL = "full"          # 房间已满
MSG_ERROR = "error"        # 错误消息
MSG_PING = "ping"          # 心跳
MSG_PONG = "pong"          # 心跳响应


def create_message(msg_type: str, **kwargs) -> str:
    """创建JSON消息"""
    data = {"type": msg_type}
    data.update(kwargs)
    return json.dumps(data, ensure_ascii=False)


def parse_message(msg: str) -> dict:
    """解析JSON消息"""
    try:
        return json.loads(msg)
    except json.JSONDecodeError:
        return {"type": MSG_ERROR, "message": "Invalid JSON"}
