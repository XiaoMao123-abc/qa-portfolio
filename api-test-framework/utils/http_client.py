# -*- coding: utf-8 -*-
"""HTTP 客户端封装。

设计意图：
1. 统一管理 base_url、超时、通用请求头，避免每条用例重复拼地址；
2. 统一记录请求与响应日志，出问题时能直接看到真实报文；
3. 对响应做最小封装，用例里可以像 self.resp.status_code / self.resp.json() 一样用。
"""

import logging
import time

import requests

logger = logging.getLogger(__name__)


class ApiResponse:
    """对 requests.Response 的轻量包装，保留原始对象便于断言细节。"""

    def __init__(self, raw: requests.Response):
        self.raw = raw
        self.status_code = raw.status_code
        self.text = raw.text
        self.elapsed_ms = int(raw.elapsed.total_seconds() * 1000)

    def json(self):
        """解析响应体为 JSON；解析失败时返回空字典，避免用例因解析异常直接崩。"""
        try:
            return self.raw.json()
        except ValueError:
            logger.warning("响应体不是合法 JSON，原文：%s", self.text[:200])
            return {}

    @property
    def headers(self):
        return self.raw.headers


class HttpClient:
    """统一的接口请求入口。

    min_interval: 两次请求之间的最小间隔（秒）。被测服务若有频控（如 httpbin
    对回显类接口限制 2 次/秒），设置该值可避免用例批量执行时被限流误判。
    设为 0 可关闭节流。
    """

    def __init__(self, base_url: str, timeout: int = 10, min_interval: float = 0.6):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.min_interval = min_interval
        self.session = requests.Session()
        self._last_request_at = 0.0

    def set_header(self, key: str, value: str):
        """设置会话级请求头，例如登录后注入 token / Cookie。"""
        self.session.headers[key] = value

    def _throttle(self):
        """按最小间隔等待，防止触发服务端频控。"""
        if self.min_interval <= 0:
            return
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_request_at = time.monotonic()

    def request(self, method: str, path: str, **kwargs) -> ApiResponse:
        self._throttle()
        url = f"{self.base_url}/{path.lstrip('/')}"
        logger.info("请求 %s %s | params=%s | json=%s",
                    method.upper(), url, kwargs.get("params"), kwargs.get("json"))

        raw = self.session.request(
            method=method.upper(),
            url=url,
            timeout=self.timeout,
            **kwargs,
        )
        resp = ApiResponse(raw)
        logger.info("响应 %s | 耗时 %sms | body=%s",
                    resp.status_code, resp.elapsed_ms, resp.text[:300])
        return resp

    def get(self, path: str, **kwargs) -> ApiResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> ApiResponse:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> ApiResponse:
        return self.request("PUT", path, **kwargs)

    def patch(self, path: str, **kwargs) -> ApiResponse:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs) -> ApiResponse:
        return self.request("DELETE", path, **kwargs)