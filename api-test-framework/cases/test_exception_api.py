# -*- coding: utf-8 -*-
"""异常与边界场景用例。

这类用例是测试岗面试最容易被追问的部分：能不能想到别人想不到的场景。
覆盖点：各类错误状态码、认证失败、超时、重定向。
"""

import pytest

from config import settings


class TestStatusCode:
    """GET /status/{code} —— 校验服务端对各类状态码的返回。"""

    @pytest.mark.parametrize(
        "code",
        [200, 201, 204, 400, 401, 403, 404, 418, 500, 502, 503],
    )
    def test_status_code(self, api, code):
        """指定状态码应被原样返回，验证接口对异常码的处理能力。"""
        resp = api.status(code)
        assert resp.status_code == code

    def test_status_301_followed(self, api):
        """301 会被 requests 自动跟随，最终应落到 200。"""
        resp = api.status(301)
        assert resp.status_code in (200, 301)


class TestAuth:
    """认证类接口 —— 校验凭据正确与错误两种分支。

    /basic-auth/{user}/{passwd} 的语义是：URL 中声明「应该匹配哪组凭据」，
    请求头携带实际凭据。两者一致返回 200，不一致或缺失返回 401。
    """

    def test_auth_success(self, api):
        """URL 声明凭据与请求头凭据一致时，应返回 200 且 authenticated 为 True。"""
        resp = api.basic_auth_with_header(
            settings.AUTH_USERNAME, settings.AUTH_PASSWORD
        )
        assert resp.status_code == 200, (
            f"认证失败，实际状态码 {resp.status_code}，响应 {resp.text[:200]}"
        )
        assert resp.json()["authenticated"] is True

    def test_auth_missing_header(self, api):
        """完全不携带认证头访问受保护接口，应返回 401 而非 5xx。"""
        resp = api.basic_auth(settings.AUTH_USERNAME, settings.AUTH_PASSWORD)
        assert resp.status_code == 401

    def test_auth_wrong_password(self, api):
        """请求头密码与 URL 声明不一致，应返回 401。"""
        resp = api.client.get(
            f"/basic-auth/{settings.AUTH_USERNAME}/{settings.AUTH_PASSWORD}",
            headers={"Authorization": "Basic YWRtaW46d3Jvbmc="},  # admin:wrong
        )
        assert resp.status_code == 401

    def test_auth_wrong_username(self, api):
        """URL 声明用户 A、请求头用用户 B 的凭据，应返回 401。"""
        import base64
        token = base64.b64encode(b"not_exist_user:password123").decode()
        resp = api.client.get(
            f"/basic-auth/{settings.AUTH_USERNAME}/{settings.AUTH_PASSWORD}",
            headers={"Authorization": f"Basic {token}"},
        )
        assert resp.status_code == 401

    def test_auth_empty_credential(self, api):
        """空凭据属于边界值，应被拒绝（4xx）而不是放行返回 200。"""
        resp = api.basic_auth("", "")
        assert 400 <= resp.status_code < 500, (
            f"空凭据应被拒绝，实际 {resp.status_code}"
        )
        assert resp.status_code != 200


class TestResponseTime:
    """响应性能相关用例。"""

    def test_normal_response_time(self, api):
        """普通接口响应耗时应控制在 3 秒内，超出说明存在性能问题。"""
        resp = api.uuid()
        assert resp.status_code == 200
        assert resp.elapsed_ms < 3000, f"响应耗时 {resp.elapsed_ms}ms 超出阈值"

    def test_delay_endpoint(self, api):
        """延迟接口应确实延迟返回，用于验证超时设置是否生效。"""
        resp = api.delay(1)
        assert resp.status_code == 200
        # 服务端承诺延迟 1 秒，实际耗时不应明显低于该值
        assert resp.elapsed_ms >= 900


class TestRedirect:
    """重定向行为校验。"""

    def test_single_redirect(self, api):
        """单次跳转后应能拿到最终 200 响应。"""
        resp = api.redirect(1)
        assert resp.status_code == 200

    def test_multi_redirect(self, api):
        """多次跳转应仍能正确跟随到终点。"""
        resp = api.redirect(3)
        assert resp.status_code == 200


class TestMalformedRequest:
    """异常请求构造 —— 模拟客户端发送不合法数据。"""

    def test_invalid_json_body(self, api):
        """发送格式错误的 JSON，服务端不应崩溃（不能返回 5xx）。"""
        resp = api.client.post(
            "/post",
            data='{"username": "tester", ',
            headers={"Content-Type": "application/json"},
        )
        assert resp.status_code < 500, (
            f"畸形 JSON 导致服务端异常，状态码 {resp.status_code}"
        )

    def test_unsupported_method(self, api):
        """对不支持的路径使用错误方法，应返回 4xx 或 405。"""
        resp = api.client.request("DELETE", "/get")
        assert 400 <= resp.status_code < 500, (
            f"应返回 4xx，实际 {resp.status_code}"
        )