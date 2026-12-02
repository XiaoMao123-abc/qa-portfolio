# -*- coding: utf-8 -*-
"""异常与边界场景用例。

这类用例是测试岗面试最容易被追问的部分：能不能想到别人想不到的场景。
覆盖点：各类错误状态码、认证失败、超时、重定向。
"""

import base64

import allure
import pytest

from config import settings


@allure.feature("状态码处理")
class TestStatusCode:
    """GET /status/{code} —— 校验服务端对各类状态码的返回。"""

    @allure.story("错误状态码")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("各类状态码应被原样返回")
    @pytest.mark.parametrize(
        "code",
        [200, 201, 204, 400, 401, 403, 404, 418, 500, 502, 503],
    )
    def test_status_code(self, api, code):
        """指定状态码应被原样返回，验证接口对异常码的处理能力。"""
        with allure.step(f"请求 /status/{code}"):
            resp = api.status(code)
        with allure.step(f"断言返回码为 {code}"):
            assert resp.status_code == code

    @allure.story("重定向")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("301 会被客户端自动跟随")
    def test_status_301_followed(self, api):
        """301 会被 requests 自动跟随，最终应落到 200。"""
        resp = api.status(301)
        assert resp.status_code in (200, 301)


@allure.feature("认证鉴权")
class TestAuth:
    """认证类接口 —— 校验凭据正确与错误两种分支。

    /basic-auth/{user}/{passwd} 的语义是：URL 中声明「应该匹配哪组凭据」，
    请求头携带实际凭据。两者一致返回 200，不一致或缺失返回 401。
    """

    @allure.story("认证成功")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.title("凭据一致时应认证通过")
    def test_auth_success(self, api):
        """URL 声明凭据与请求头凭据一致时，应返回 200 且 authenticated 为 True。"""
        with allure.step("携带正确的 Authorization 头请求受保护接口"):
            resp = api.basic_auth_with_header(
                settings.AUTH_USERNAME, settings.AUTH_PASSWORD
            )
        with allure.step("断言认证通过"):
            assert resp.status_code == 200, (
                f"认证失败，实际状态码 {resp.status_code}，响应 {resp.text[:200]}"
            )
            assert resp.json()["authenticated"] is True

    @allure.story("认证失败")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("缺失认证头应返回 401")
    def test_auth_missing_header(self, api):
        """完全不携带认证头访问受保护接口，应返回 401 而非 5xx。"""
        with allure.step("不携带任何认证头访问受保护接口"):
            resp = api.basic_auth(settings.AUTH_USERNAME, settings.AUTH_PASSWORD)
        with allure.step("断言返回 401 而非服务端异常"):
            assert resp.status_code == 401

    @allure.story("认证失败")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("密码错误应返回 401")
    def test_auth_wrong_password(self, api):
        """请求头密码与 URL 声明不一致，应返回 401。"""
        token = base64.b64encode(b"admin:wrong").decode()
        with allure.step("使用错误密码构造 Authorization 头"):
            resp = api.client.get(
                f"/basic-auth/{settings.AUTH_USERNAME}/{settings.AUTH_PASSWORD}",
                headers={"Authorization": f"Basic {token}"},
            )
        with allure.step("断言返回 401"):
            assert resp.status_code == 401

    @allure.story("认证失败")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("用户名不匹配应返回 401")
    def test_auth_wrong_username(self, api):
        """URL 声明用户 A、请求头用用户 B 的凭据，应返回 401。"""
        token = base64.b64encode(b"not_exist_user:password123").decode()
        with allure.step("URL 声明 admin，请求头使用不存在的用户"):
            resp = api.client.get(
                f"/basic-auth/{settings.AUTH_USERNAME}/{settings.AUTH_PASSWORD}",
                headers={"Authorization": f"Basic {token}"},
            )
        with allure.step("断言返回 401"):
            assert resp.status_code == 401

    @allure.story("认证边界")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("空凭据应被拒绝")
    def test_auth_empty_credential(self, api):
        """空凭据属于边界值，应被拒绝（4xx）而不是放行返回 200。"""
        with allure.step("以空用户名与空密码发起请求"):
            resp = api.basic_auth("", "")
        with allure.step("断言请求被拒绝，不能返回 200"):
            assert 400 <= resp.status_code < 500, (
                f"空凭据应被拒绝，实际 {resp.status_code}"
            )


@allure.feature("响应性能")
class TestResponseTime:
    """响应性能相关用例。"""

    @allure.story("响应耗时")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("普通接口响应应低于 3 秒")
    def test_normal_response_time(self, api):
        """普通接口响应耗时应控制在 3 秒内，超出说明存在性能问题。"""
        with allure.step("请求 /uuid 并记录耗时"):
            resp = api.uuid()
        with allure.step(f"断言耗时 {resp.elapsed_ms}ms 低于 3000ms"):
            assert resp.status_code == 200
            assert resp.elapsed_ms < 3000, f"响应耗时 {resp.elapsed_ms}ms 超出阈值"

    @allure.story("延迟接口")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("延迟接口应确实延迟返回")
    def test_delay_endpoint(self, api):
        """延迟接口应确实延迟返回，用于验证超时设置是否生效。"""
        with allure.step("请求延迟 1 秒的接口"):
            resp = api.delay(1)
        with allure.step(f"断言实际耗时 {resp.elapsed_ms}ms 不低于 900ms"):
            assert resp.status_code == 200
            assert resp.elapsed_ms >= 900


@allure.feature("重定向")
class TestRedirect:
    """重定向行为校验。"""

    @allure.story("单次跳转")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("单次跳转应到达终点")
    def test_single_redirect(self, api):
        """单次跳转后应能拿到最终 200 响应。"""
        resp = api.redirect(1)
        assert resp.status_code == 200

    @allure.story("多次跳转")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("多次跳转应正确跟随")
    def test_multi_redirect(self, api):
        """多次跳转应仍能正确跟随到终点。"""
        resp = api.redirect(3)
        assert resp.status_code == 200


@allure.feature("异常请求")
class TestMalformedRequest:
    """异常请求构造 —— 模拟客户端发送不合法数据。"""

    @allure.story("畸形请求体")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("畸形 JSON 不得导致服务端崩溃")
    def test_invalid_json_body(self, api):
        """发送格式错误的 JSON，服务端不应崩溃（不能返回 5xx）。"""
        with allure.step("发送缺少闭合括号的 JSON 字符串"):
            resp = api.client.post(
                "/post",
                data='{"username": "tester", ',
                headers={"Content-Type": "application/json"},
            )
        with allure.step(f"断言返回码 {resp.status_code} 小于 500"):
            assert resp.status_code < 500, (
                f"畸形 JSON 导致服务端异常，状态码 {resp.status_code}"
            )

    @allure.story("方法不匹配")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("不支持的方法应返回 4xx")
    def test_unsupported_method(self, api):
        """对不支持的路径使用错误方法，应返回 4xx 或 405。"""
        resp = api.client.request("DELETE", "/get")
        assert 400 <= resp.status_code < 500, (
            f"应返回 4xx，实际 {resp.status_code}"
        )