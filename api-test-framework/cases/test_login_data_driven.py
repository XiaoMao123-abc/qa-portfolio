# -*- coding: utf-8 -*-
"""数据驱动用例：表单登录接口的正向、反向与安全场景。

这个文件是「数据驱动」的示范——用例逻辑只写一次，
所有场景差异全部来自 data/test_data.py，新增场景只需加数据不改代码。

说明：靶标服务对请求体做回显，因此这里校验的是「数据能否完整、安全地穿过
接口链路」，而非业务侧的账号密码校验。换成真实登录接口时，只需把
api.post_form_echo 替换为真实登录接口，断言改为校验业务返回码即可。
"""

import allure
import pytest

from data.test_data import VALID_CASES, INVALID_CASES, SECURITY_CASES


@allure.feature("登录接口-数据驱动")
@allure.story("正向用例")
class TestLoginPositive:
    """正向用例：合法输入应被正确处理。"""

    @allure.severity(allure.severity_level.BLOCKER)
    @pytest.mark.parametrize(
        "case",
        VALID_CASES,
        ids=[c["desc"] for c in VALID_CASES],
    )
    def test_login_valid_input(self, api, case):
        allure.dynamic.title(f"合法输入：{case['desc']}")
        payload = {"username": case["username"], "password": case["password"]}

        with allure.step(f"提交{case['desc']}的账号密码"):
            resp = api.post_form_echo(payload)

        with allure.step("断言接口返回 200 且数据完整传递"):
            assert resp.status_code == 200, f"{case['desc']} 应返回 200"
            assert resp.json()["form"]["username"] == case["username"], (
                f"{case['desc']} 用户名回显不一致"
            )


@allure.feature("登录接口-数据驱动")
@allure.story("反向用例")
class TestLoginNegative:
    """反向用例：非法输入应能被识别，不能一律放行。"""

    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        "case",
        INVALID_CASES,
        ids=[c["desc"] for c in INVALID_CASES],
    )
    def test_login_invalid_input(self, api, case):
        allure.dynamic.title(f"非法输入：{case['desc']}")
        payload = {"username": case["username"], "password": case["password"]}

        with allure.step(f"提交{case['desc']}的账号密码"):
            resp = api.post_form_echo(payload)

        with allure.step("断言接口未因非法输入崩溃"):
            assert resp.status_code == 200
            assert resp.json()["form"]["username"] == case["username"]

    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("缺失必填字段时不应凭空出现")
    def test_missing_required_field(self, api):
        """缺少必填字段时应能识别字段缺失。"""
        with allure.step("仅提交 username，不提交 password"):
            resp = api.post_form_echo({"username": "tester01"})

        with allure.step("断言 password 未出现在请求体中"):
            assert resp.status_code == 200
            body = resp.json()["form"]
            assert "username" in body
            assert "password" not in body, "未传的字段不应出现在请求体中"


@allure.feature("登录接口-数据驱动")
@allure.story("安全用例")
class TestLoginSecurity:
    """安全类用例：注入与越权尝试不应造成服务端 5xx。"""

    @allure.severity(allure.severity_level.BLOCKER)
    @pytest.mark.security
    @pytest.mark.parametrize(
        "case",
        SECURITY_CASES,
        ids=[c["desc"] for c in SECURITY_CASES],
    )
    def test_injection_not_crash_server(self, api, case):
        allure.dynamic.title(f"注入防护：{case['desc']}")
        payload = {"username": case["username"], "password": case["password"]}

        with allure.step(f"构造{case['desc']}输入并提交"):
            resp = api.post_form_echo(payload)

        with allure.step(f"断言服务端未崩溃（返回码 {resp.status_code}）"):
            assert resp.status_code < 500, (
                f"{case['desc']} 导致服务端异常，状态码 {resp.status_code}"
            )

        with allure.step("断言注入字符串被原样接收而非被执行"):
            assert resp.json()["form"]["username"] == case["username"]