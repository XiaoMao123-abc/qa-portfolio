# -*- coding: utf-8 -*-
"""pytest 全局 fixture 与钩子。

这里放置跨用例共享的对象（客户端、接口实例）以及日志 / Allure 报告的
运行环境信息，用例文件里通过 fixture 名字直接引用，不需要 import 具体实现。
"""

import logging
import os
import sys

import pytest

# 保证在任意目录下执行 pytest 都能找到 config / api / utils
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config import settings          # noqa: E402
from utils.http_client import HttpClient   # noqa: E402
from api.httpbin_api import HttpbinApi     # noqa: E402


def pytest_configure(config):
    """会话启动时初始化日志，并把运行环境写入 Allure 报告。"""
    os.makedirs(settings.LOG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(
                os.path.join(settings.LOG_DIR, "api-test.log"),
                encoding="utf-8",
            ),
        ],
    )

    # Allure 环境信息（显示在报告首页 Environment 区块）
    allure_dir = getattr(config.option, "allure_report_dir", None)
    if allure_dir:
        os.makedirs(allure_dir, exist_ok=True)
        env = {
            "BASE_URL": settings.BASE_URL,
            "Python": sys.version.split()[0],
            "Platform": sys.platform,
            "Timeout(s)": str(settings.TIMEOUT),
            "Throttle(s)": str(getattr(settings, "MIN_INTERVAL", 0.6)),
        }
        with open(os.path.join(allure_dir, "environment.properties"),
                  "w", encoding="utf-8") as f:
            for k, v in env.items():
                f.write(f"{k}={v}\n")

        # 便于在报告中标注被测对象
        with open(os.path.join(allure_dir, "categories.json"),
                  "w", encoding="utf-8") as f:
            f.write(
                '[{"name": "服务端异常", "matchedStatuses": ["broken"]},'
                ' {"name": "断言失败", "matchedStatuses": ["failed"]}]'
            )


@pytest.fixture(scope="session")
def client():
    """会话级 HTTP 客户端：整轮测试共用一个 Session，复用连接。"""
    c = HttpClient(settings.BASE_URL, timeout=settings.TIMEOUT)
    yield c
    c.session.close()


@pytest.fixture(scope="session")
def api(client):
    """接口实例，供各用例文件直接使用。"""
    return HttpbinApi(client)


@pytest.fixture
def auth_headers():
    """认证请求头 fixture，供需要鉴权的用例引用。"""
    import base64
    token = base64.b64encode(
        f"{settings.AUTH_USERNAME}:{settings.AUTH_PASSWORD}".encode()
    ).decode()
    return {"Authorization": f"Basic {token}"}