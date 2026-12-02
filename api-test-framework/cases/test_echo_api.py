# -*- coding: utf-8 -*-
"""请求回显类接口用例。

覆盖点：
- 正常场景：参数、JSON 体、表单、请求头能否被服务端正确接收
- 异常场景：参数缺失、类型错误、超长值、特殊字符
- 边界场景：空值、超长字符串、中文与 emoji
"""

import allure
import pytest


@allure.feature("请求回显接口")
class TestGetEcho:
    """GET /get —— 校验查询参数传递。"""

    @allure.story("查询参数传递")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("单参数应原样回显")
    def test_single_param(self, api):
        """单个查询参数应原样回显。"""
        with allure.step("发送携带 page=2 的 GET 请求"):
            resp = api.get_echo(page="2")
        with allure.step("断言状态码为 200 且参数被正确回显"):
            assert resp.status_code == 200
            assert resp.json()["args"]["page"] == "2"

    @allure.story("查询参数传递")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("多参数应全部回显")
    def test_multi_params(self, api):
        """多个查询参数应全部回显，顺序不影响结果。"""
        with allure.step("同时传入 keyword / page / size 三个参数"):
            resp = api.get_echo(keyword="python", page="3", size="20")
        with allure.step("断言三个参数均被回显"):
            assert resp.status_code == 200
            args = resp.json()["args"]
            assert args["keyword"] == "python"
            assert args["page"] == "3"
            assert args["size"] == "20"

    @allure.story("查询参数传递")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("不带参数时 args 应为空对象")
    def test_no_param(self, api):
        """不带参数时 args 应为空字典（边界场景）。"""
        resp = api.get_echo()
        assert resp.status_code == 200
        assert resp.json()["args"] == {}

    @allure.story("参数边界值")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("参数取边界值与特殊字符")
    @pytest.mark.parametrize(
        "value, desc",
        [
            ("", "空字符串"),
            ("a" * 500, "超长字符串"),
            ("中文参数值", "中文字符"),
            ("a b c", "含空格"),
            ("test@#$%^&*()", "特殊字符"),
            ("<script>alert(1)</script>", "脚本注入尝试"),
        ],
        ids=["空字符串", "超长500字符", "中文字符", "含空格", "特殊字符", "XSS注入尝试"],
    )
    def test_param_boundary_values(self, api, value, desc):
        """参数取边界值与特殊字符时，接口应正常返回且不回显成错乱数据。"""
        with allure.step(f"传入{desc}，值为前 30 字符：{value[:30]}"):
            resp = api.get_echo(q=value)
        with allure.step(f"断言{desc}场景返回 200 且回显值一致"):
            assert resp.status_code == 200, f"{desc} 场景应返回 200"
            assert resp.json()["args"]["q"] == value, f"{desc} 回显值不一致"


@allure.feature("请求回显接口")
class TestPostEcho:
    """POST /post —— 校验请求体传递。"""

    @allure.story("JSON 请求体")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.title("JSON 体字段应被完整解析")
    def test_json_body(self, api):
        """JSON 请求体的字段应被完整解析并回显。"""
        payload = {"username": "tester", "age": 25, "active": True}
        with allure.step("提交含字符串、整数、布尔值的 JSON 体"):
            resp = api.post_json_echo(payload)
        with allure.step("断言字段类型与值均无丢失"):
            assert resp.status_code == 200
            body = resp.json()
            assert body["json"]["username"] == "tester"
            assert body["json"]["age"] == 25
            assert body["json"]["active"] is True
            assert "application/json" in body["headers"]["Content-Type"]

    @allure.story("JSON 请求体")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("嵌套 JSON 应保持层级结构")
    def test_nested_json(self, api):
        """嵌套结构的 JSON 应保持层级不变。"""
        payload = {"user": {"name": "张三", "roles": ["qa", "dev"]}}
        resp = api.post_json_echo(payload)
        assert resp.status_code == 200
        assert resp.json()["json"]["user"]["roles"] == ["qa", "dev"]

    @allure.story("JSON 请求体")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("空 JSON 对象应正常返回")
    def test_empty_json(self, api):
        """空 JSON 对象属于边界值，应正常返回且 json 字段为空。"""
        resp = api.post_json_echo({})
        assert resp.status_code == 200
        assert resp.json()["json"] == {}

    @allure.story("表单提交")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("表单提交不应被解析为 JSON")
    def test_form_data(self, api):
        """表单提交应出现在 form 字段而非 json 字段。"""
        resp = api.post_form_echo({"username": "tester", "pwd": "123456"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["form"]["username"] == "tester"
        assert body["json"] is None, "表单提交不应被解析为 JSON"


@allure.feature("请求回显接口")
class TestOtherMethods:
    """PUT / PATCH / DELETE —— 校验各方法的可用性。"""

    @allure.story("HTTP 方法覆盖")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("PUT 方法应可用")
    def test_put(self, api):
        resp = api.put_echo({"status": "updated"})
        assert resp.status_code == 200
        assert resp.json()["json"]["status"] == "updated"

    @allure.story("HTTP 方法覆盖")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("PATCH 方法应可用")
    def test_patch(self, api):
        resp = api.patch_echo({"status": "patched"})
        assert resp.status_code == 200
        assert resp.json()["json"]["status"] == "patched"

    @allure.story("HTTP 方法覆盖")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("DELETE 方法应可用")
    def test_delete(self, api):
        resp = api.delete_echo()
        assert resp.status_code == 200


@allure.feature("请求头校验")
class TestHeaders:
    """GET /headers —— 校验请求头下发。"""

    @allure.story("自定义请求头")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("自定义请求头应被服务端收到")
    def test_custom_header(self, api):
        """自定义请求头应被服务端收到。"""
        with allure.step("添加 X-Test-Case: header-001 请求头"):
            resp = api.headers_echo({"X-Test-Case": "header-001"})
        with allure.step("断言服务端收到该请求头"):
            assert resp.status_code == 200
            assert resp.json()["headers"]["X-Test-Case"] == "header-001"

    @allure.story("默认请求头")
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("默认应携带 User-Agent")
    def test_user_agent_present(self, api):
        """默认应携带 User-Agent，缺失会导致部分服务拒绝请求。"""
        resp = api.headers_echo()
        assert resp.status_code == 200
        assert resp.json()["headers"].get("User-Agent")