"""RANDOM.ORG API 错误类型。"""


class RandomOrgError(Exception):
    """所有 random.org 相关异常的基类。"""


class QuotaExceededError(RandomOrgError):
    """配额不足。"""


class InvalidParamsError(RandomOrgError):
    """请求参数无效。"""


class RateLimitError(RandomOrgError):
    """请求过于频繁，需要等待 advisoryDelay。"""


class NetworkError(RandomOrgError):
    """网络连接失败。"""


class ApiKeyError(RandomOrgError):
    """API Key 无效或未提供。"""


# JSON-RPC 错误码映射
ERROR_CODES = {
    1: "解析错误 (Parse Error)",
    2: "无效请求 (Invalid Request)",
    3: "方法不存在 (Method Not Found)",
    4: "无效参数 (Invalid Params)",
    5: "内部错误 (Internal Error)",
    10: "无效或未提供 API Key",
    11: "API Key 被禁用或已删除",
    12: "配额不足",
    13: "每个 IP 的每日请求数超限",
    14: "每个 IP 的每日位数超限",
    15: "请求参数超出允许范围",
    16: "已废弃的方法",
    17: "不支持的数字基",
    20: "API Key 不存在",
    21: "仅允许通过 HTTPS 访问",
    22: "请求来源 IP 与 API Key 绑定 IP 不匹配",
    23: "API Key 已过期",
    24: "账号超过 API 配额管理限制",
    30: "请求次数过多，等待 advisory delay",
    31: "临时服务器超载",
    32: "临时服务器错误",
    100: "客户端在 advisory delay 之前发出了请求",
    101: "结果尚未准备好",
    102: "结果已检索",
    103: "结果已过期",
    110: "IP 已被封禁",
}


def raise_for_error(error_obj: dict) -> None:
    """根据 JSON-RPC 错误对象抛出对应异常。"""
    code = error_obj.get("code", 0)
    message = error_obj.get("message", "未知错误")
    data = error_obj.get("data", [])

    detail = ERROR_CODES.get(code, "未知错误码")
    full_msg = f"[{code}] {detail}: {message}"
    if data:
        full_msg += f" | data={data}"

    if code == 12:
        raise QuotaExceededError(full_msg)
    elif code in (10, 20, 21, 22, 23, 24):
        raise ApiKeyError(full_msg)
    elif code in (4, 15, 17):
        raise InvalidParamsError(full_msg)
    elif code in (30, 100):
        raise RateLimitError(full_msg)
    elif code in (31, 32):
        raise NetworkError(full_msg)
    else:
        raise RandomOrgError(full_msg)
