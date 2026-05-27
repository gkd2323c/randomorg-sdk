"""RANDOM.ORG 真随机数 SDK。

基于大气噪声的真随机数生成服务 Python 封装。
使用前需要从 https://api.random.org/api-keys 免费申请 API Key。

快速开始:
    >>> from randomorg import RandomOrgClient
    >>> client = RandomOrgClient(api_key="your-api-key-here")
    >>> client.integers(6, 1, 6)  # 掷骰子
    [3, 1, 5, 6, 2, 4]
    >>> client.dice(2)            # 掷两次骰子
    [4, 1]
    >>> client.coin()             # 抛硬币
    ['正面']
    >>> client.shuffle([1,2,3,4,5])  # 随机打乱
    [3, 5, 1, 4, 2]
"""

from .client import RandomOrgClient
from .errors import (
    RandomOrgError,
    QuotaExceededError,
    InvalidParamsError,
    RateLimitError,
    NetworkError,
    ApiKeyError,
)

__version__ = "0.1.0"
__all__ = [
    "RandomOrgClient",
    "RandomOrgError",
    "QuotaExceededError",
    "InvalidParamsError",
    "RateLimitError",
    "NetworkError",
    "ApiKeyError",
]
