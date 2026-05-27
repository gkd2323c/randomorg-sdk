# RANDOM.ORG Python SDK

基于 [random.org](https://www.random.org) 的真随机数 API 封装。random.org 使用大气噪声生成真正的随机数，与伪随机数生成器（PRNG）不同，其结果不可预测。

GitHub: [gkd2323c/randomorg-sdk](https://github.com/gkd2323c/randomorg-sdk)

## 安装

```bash
pip install git+https://github.com/gkd2323c/randomorg-sdk.git
# 或从本地路径安装
pip install -e ./randomorg-sdk
```

## 快速开始

```python
from randomorg import RandomOrgClient

# 需要从 https://api.random.org/api-keys 免费申请 API Key
client = RandomOrgClient(api_key="your-api-key")

# 掷骰子
client.integers(6, 1, 6)           # [3, 1, 5, 6, 2, 4]

# 洗牌（52 张不重复）
client.integers(52, 1, 52, False)

# 随机小数
client.decimal_fractions(5)        # [0.348, 0.912, 0.176, 0.884, 0.230]

# 正态分布
client.gaussians(10, mean=50, standard_deviation=10)

# 生成密码
client.passwords(5, 16, symbols=True)

# UUID
client.uuids(3)                    # ["550e8400-...", ...]
```

## 便利方法

```python
# 掷骰子
client.dice(2)                     # 掷两次

# 抛硬币
client.coin()                      # ['正面'] 或 ['反面']

# 随机打乱
client.shuffle([1,2,3,4,5])        # [3, 5, 1, 4, 2]

# 抽奖
client.lottery_pick(100, 5)        # 从 1-100 中抽 5 个不重复号码

# 查配额
client.usage()
```

## 高级用法

```python
# 配置代理（适用于受限网络环境）
client = RandomOrgClient(api_key="...", proxy="http://127.0.0.1:7897")

# 预生成随机化（可复现的结果）
client.integers(6, 1, 6, pregenerated_randomization={"date": "2024-01-01"})
client.integers(6, 1, 6, pregenerated_randomization={"id": "my-session"})

# 禁用自动等待（手动控制请求间隔）
client = RandomOrgClient(api_key="...", auto_wait=False)

# 上下文管理器
with RandomOrgClient(api_key="...") as client:
    data = client.integers(10, 1, 100)
```

## API Key 获取

1. 访问 https://api.random.org/api-keys
2. 注册免费账号
3. 创建一个 API Key
4. 免费配额：每日约 1,000,000 bits + 10,000 次请求

## 错误处理

```python
from randomorg import (
    RandomOrgError, QuotaExceededError,
    InvalidParamsError, RateLimitError, NetworkError
)

try:
    nums = client.integers(6, 1, 6)
except QuotaExceededError:
    print("配额用完了，明天再试")
except RateLimitError:
    print("请求太频繁")
except NetworkError:
    print("网络连接失败，检查代理设置")
```

## API 参考

| 方法 | 对应 Random.org API | 说明 |
|---|---|---|
| `integers()` | `generateIntegers` | 随机整数 |
| `integer_sequences()` | `generateIntegerSequences` | 多组随机整数序列 |
| `decimal_fractions()` | `generateDecimalFractions` | [0, 1) 随机小数 |
| `gaussians()` | `generateGaussians` | 正态分布 |
| `strings()` | `generateStrings` | 随机字符串 |
| `passwords()` | - | 安全密码封装 |
| `uuids()` | `generateUUIDs` | UUID v4 |
| `blobs()` | `generateBlobs` | 原始随机字节 |
| `usage()` | `getUsage` | 配额查询 |

## 许可证

MIT
