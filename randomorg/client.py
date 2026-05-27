"""RANDOM.ORG JSON-RPC API 核心客户端。"""

from __future__ import annotations

import time
import json
import logging
from typing import Any, Optional
from urllib.request import Request, urlopen, build_opener, ProxyHandler, install_opener
from urllib.error import URLError

from .errors import raise_for_error, NetworkError, RandomOrgError

log = logging.getLogger(__name__)

BASE_URL = "https://api.random.org/json-rpc/4/invoke"
DEFAULT_TIMEOUT = 30


class RandomOrgClient:
    """RANDOM.ORG JSON-RPC API 客户端。

    使用大气噪声生成的真随机数，适合抽奖、密码生成、统计采样等场景。

    Args:
        api_key: RANDOM.ORG API Key（从 https://api.random.org/api-keys 免费申请）
        timeout: HTTP 请求超时秒数
        auto_wait: 是否在收到 advisoryDelay 后自动等待再发下一个请求
        proxy: HTTP 代理地址，如 "http://127.0.0.1:7897"

    Usage:
        >>> client = RandomOrgClient(api_key="your-key")
        >>> nums = client.integers(n=6, min=1, max=6)  # 掷骰子
        >>> print(nums)
        [3, 5, 1, 6, 4, 2]
    """

    def __init__(
        self,
        api_key: str,
        timeout: int = DEFAULT_TIMEOUT,
        auto_wait: bool = True,
        proxy: Optional[str] = None,
    ):
        if not api_key or not api_key.strip():
            raise ValueError("api_key 不能为空，请从 https://api.random.org/api-keys 申请")

        self._api_key = api_key.strip()
        self._timeout = timeout
        self._auto_wait = auto_wait
        self._last_delay = 0
        self._request_id = 0

        # 配置代理
        if proxy:
            proxy_handler = ProxyHandler({"https": proxy, "http": proxy})
            opener = build_opener(proxy_handler)
            install_opener(opener)
            log.info("已配置代理: %s", proxy)

    # ── 核心 JSON-RPC 调用 ──────────────────────────────────

    def _call(self, method: str, params: dict) -> dict:
        """执行一次 JSON-RPC 请求。"""
        if self._auto_wait and self._last_delay > 0:
            log.debug("等待 advisoryDelay: %dms", self._last_delay)
            time.sleep(self._last_delay / 1000)
            self._last_delay = 0

        self._request_id += 1
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": self._request_id,
        }
        body = json.dumps(payload).encode("utf-8")

        try:
            req = Request(
                BASE_URL,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=self._timeout) as resp:
                response: dict = json.loads(resp.read().decode("utf-8"))
        except URLError as e:
            raise NetworkError(f"网络请求失败: {e.reason}") from e
        except json.JSONDecodeError as e:
            raise RandomOrgError(f"响应解析失败: {e}") from e

        # 处理错误
        if "error" in response and response["error"] is not None:
            raise_for_error(response["error"])

        result = response.get("result", {})

        # 记录 advisoryDelay 供下次请求使用
        delay = result.get("advisoryDelay", 0)
        if delay > 0:
            self._last_delay = delay

        return result

    # ── 配额信息 ────────────────────────────────────────────

    def usage(self) -> dict:
        """查询当前 API Key 的配额使用情况。

        Returns:
            {
                "status": "ok",
                "bitsUsed": 123,
                "bitsLeft": 999877,
                "requestsLeft": 9999,
                "totalBits": 1000000,
                "totalRequests": 10000
            }
        """
        return self._call("getUsage", {"apiKey": self._api_key})

    # ── 整数生成 ────────────────────────────────────────────

    def integers(
        self,
        n: int,
        min: int,
        max: int,
        replacement: bool = True,
        base: int = 10,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list:
        """生成指定区间的真随机整数。

        Args:
            n: 需要多少个随机整数 [1, 10000]
            min: 取值范围下界 [-1e9, 1e9]
            max: 取值范围上界 [-1e9, 1e9]
            replacement: 是否允许重复（True=允许重复，False=不重复）
            base: 进制，支持 2/8/10/16
            pregenerated_randomization: 预生成随机化参数
                {"date": "YYYY-MM-DD"} 或 {"id": "标识符"}

        Returns:
            随机整数列表

        Usage:
            >>> client.integers(6, 1, 6)       # 掷 6 次骰子
            >>> client.integers(52, 1, 52, False)  # 洗一副牌
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
            "min": min,
            "max": max,
            "replacement": replacement,
            "base": base,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateIntegers", params)
        return result["random"]["data"]

    # ── 整数序列生成 ────────────────────────────────────────

    def integer_sequences(
        self,
        sequences: list[dict],
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[list[int]]:
        """生成一组随机整数序列（每序列可独立配置）。

        Args:
            sequences: 序列定义列表，每项为 {n, min, max, replacement?, base?}
            pregenerated_randomization: 预生成随机化参数

        Returns:
            每个序列的随机整数列表的列表

        Usage:
            >>> client.integer_sequences([
            ...     {"n": 5, "min": 1, "max": 10},
            ...     {"n": 3, "min": 100, "max": 999, "replacement": False},
            ... ])
        """
        params: dict[str, Any] = {
            "apiKey": self._api_key,
            "sequences": sequences,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateIntegerSequences", params)
        return result["random"]["data"]

    # ── 小数生成 ────────────────────────────────────────────

    def decimal_fractions(
        self,
        n: int,
        decimal_places: int = 8,
        replacement: bool = True,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[float]:
        """生成 [0, 1) 范围内的真随机小数。

        Args:
            n: 需要多少个数 [1, 10000]
            decimal_places: 小数位数 [1, 20]
            replacement: 是否允许重复
            pregenerated_randomization: 预生成随机化参数

        Returns:
            随机浮点数列表
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
            "decimalPlaces": decimal_places,
            "replacement": replacement,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateDecimalFractions", params)
        return result["random"]["data"]

    # ── 高斯分布生成 ────────────────────────────────────────

    def gaussians(
        self,
        n: int,
        mean: float = 0.0,
        standard_deviation: float = 1.0,
        significant_digits: int = 8,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[float]:
        """生成正态分布的真随机数。

        Args:
            n: 需要多少个数 [1, 10000]
            mean: 均值
            standard_deviation: 标准差
            significant_digits: 有效位数 [1, 20]
            pregenerated_randomization: 预生成随机化参数

        Returns:
            符合正态分布的随机浮点数列表
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
            "mean": mean,
            "standardDeviation": standard_deviation,
            "significantDigits": significant_digits,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateGaussians", params)
        return result["random"]["data"]

    # ── 字符串生成 ──────────────────────────────────────────

    def strings(
        self,
        n: int,
        length: int,
        characters: str = "abcdefghijklmnopqrstuvwxyz",
        replacement: bool = True,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[str]:
        """生成真随机字符串。

        Args:
            n: 需要多少个字符串 [1, 10000]
            length: 每个字符串的长度 [1, 20]
            characters: 允许使用的字符集（默认小写字母）
            replacement: 是否允许同一字符串内重复字符
            pregenerated_randomization: 预生成随机化参数

        Returns:
            随机字符串列表

        Usage:
            >>> client.strings(5, 8, "abcdefghijklmnopqrstuvwxyz0123456789")
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
            "length": length,
            "characters": characters,
            "replacement": replacement,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateStrings", params)
        return result["random"]["data"]

    def passwords(
        self,
        n: int,
        length: int,
        include_digits: bool = True,
        include_uppercase: bool = True,
        include_lowercase: bool = True,
        include_symbols: bool = False,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[str]:
        """生成安全密码。

        基于 random.org 真随机数的密码生成器。

        Args:
            n: 需要多少个密码 [1, 10000]
            length: 每个密码的长度 [1, 20]
            include_digits: 是否包含数字
            include_uppercase: 是否包含大写字母
            include_lowercase: 是否包含小写字母
            include_symbols: 是否包含符号
            pregenerated_randomization: 预生成随机化参数

        Returns:
            密码字符串列表
        """
        chars = ""
        if include_lowercase:
            chars += "abcdefghijklmnopqrstuvwxyz"
        if include_uppercase:
            chars += "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        if include_digits:
            chars += "0123456789"
        if include_symbols:
            chars += r"!@#$%^&*()_+-=[]{}|;:,.<>?"

        if not chars:
            raise ValueError("至少选择一种字符类型")

        return self.strings(n, length, chars, replacement=True,
                            pregenerated_randomization=pregenerated_randomization)

    # ── UUID 生成 ───────────────────────────────────────────

    def uuids(
        self,
        n: int,
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[str]:
        """生成符合 RFC 4122 v4 的真随机 UUID。

        Args:
            n: 需要多少个 UUID [1, 1000]
            pregenerated_randomization: 预生成随机化参数

        Returns:
            UUID 字符串列表
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateUUIDs", params)
        return result["random"]["data"]

    # ── 原始字节生成 ────────────────────────────────────────

    def blobs(
        self,
        n: int,
        size: int,
        format: str = "base64",
        pregenerated_randomization: Optional[dict] = None,
    ) -> list[str]:
        """生成真随机原始字节。

        Args:
            n: 需要多少个 blob [1, 100]
            size: 每个 blob 的大小（字节数）[1, 131072]（128KB）
            format: 返回格式，'base64' 或 'hex'
            pregenerated_randomization: 预生成随机化参数

        Returns:
            编码后的随机字节字符串列表
        """
        params = {
            "apiKey": self._api_key,
            "n": n,
            "size": size,
            "format": format,
        }
        if pregenerated_randomization is not None:
            params["pregeneratedRandomization"] = pregenerated_randomization

        result = self._call("generateBlobs", params)
        return result["random"]["data"]

    # ── 便利方法 ────────────────────────────────────────────

    def dice(self, n: int = 1, sides: int = 6) -> list[int]:
        """掷骰子。"""
        return self.integers(n, 1, sides, replacement=True)

    def coin(self, n: int = 1) -> list[str]:
        """抛硬币。"""
        results = self.integers(n, 0, 1, replacement=True)
        return ["正面" if v == 0 else "反面" for v in results]

    def shuffle(self, items: list) -> list:
        """用真随机数打乱列表。返回新列表，不修改原列表。"""
        n = len(items)
        if n <= 1:
            return list(items)
        indices = self.integers(n, 0, n - 1, replacement=False)
        return [items[i] for i in indices]

    def lottery_pick(self, total: int, picks: int) -> list[int]:
        """抽奖：从 [1, total] 中抽取 picks 个不重复号码。"""
        return self.integers(picks, 1, total, replacement=False)

    def __enter__(self) -> "RandomOrgClient":
        return self

    def __exit__(self, *args) -> None:
        pass
