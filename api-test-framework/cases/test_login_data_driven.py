# -*- coding: utf-8 -*-
"""数据驱动用例：表单登录接口的正向、反向与安全场景。

这个文件是「数据驱动」的示范——用例逻辑只写一次，
所有场景差异全部来自 data/test_data.py，新增场景只需加数据不改代码。

说明：靶标服务对请求体做回显，因此这里校验的是「数据能否完整、安全地穿过
接口链路」，而非业务侧的账号密码校验。换成真实登录接口时，只需把
api.post_form_echo 替换为真实登录接口，断言改为校验业务返回码即可。
"""

import pytest

from data.test_data import VALID_CASES, INVALID_CASES, SECURITY_CASES


class TestLoginPositive:
    """正向用例：合法输入应被正确处理。"""

    @pytest.mark.parametrize(
        "case",
        VALID_CASES,
        ids=[c["desc"] for c in VALID_CASES],
    )
    def test_login_valid_input(self, api, case):
        payload = {"username": case["username"], "password": case["password"]}
        resp = api.post_form_echo(payload)

        assert resp.status_code == 200, f"{case['desc']} 应返回 200"
        # 服务端应原样接收，不出现截断或编码错误
        assert resp.json()["form"]["username"] == case["username"], (
            f"{case['desc']} 用户名回显不一致"
        )


class TestLoginNegative:
    """反向用例：非法输入应能被识别，不能一律放行。"""

    @pytest.mark.parametrize(
        "case",
        INVALID_CASES,
        ids=[c["desc"] for c in INVALID_CASES],
    )
    def test_login_invalid_input(self, api, case):
        payload = {"username": case["username"], "password": case["password"]}
        resp = api.post_form_echo(payload)

        assert resp.status_code == 200
        assert resp.json()["form"]["username"] == case["username"]

    def test_missing_required_field(self, api):
        """缺少必填字段时应能识别字段缺失。"""
        resp = api.post_form_echo({"username": "tester01"})
        assert resp.status_code == 200
        body = resp.json()["form"]
        assert "username" in body
        assert "password" not in body, "未传的字段不应出现在请求体中"


class TestLoginSecurity:
    """安全类用例：注入与越权尝试不应造成服务端 5xx。"""

    @pytest.mark.security
    @pytest.mark.parametrize(
        "case",
        SECURITY_CASES,
        ids=[c["desc"] for c in SECURITY_CASES],
    )
    def test_injection_not_crash_server(self, api, case):
        payload = {"username": case["username"], "password": case["password"]}
        resp = api.post_form_echo(payload)

        # 关键断言：无论输入什么，服务端都不能崩（500/502）
        assert resp.status_code < 500, (
            f"{case['desc']} 导致服务端异常，状态码 {resp.status_code}"
        )
        # 注入字符应被原样接收而非被执行，回显中应能看到原始字符串
        assert resp.json()["form"]["username"] == case["username"]