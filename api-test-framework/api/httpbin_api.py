# -*- coding: utf-8 -*-
"""被测服务的接口封装层。

约定：
- 每类业务接口一个类，方法只负责拼路径与参数，不做断言；
- 断言一律放在 cases 层，保证接口层可被不同用例复用；
- 新增接口时在此追加方法，不要在用例里直接拼 URL。
"""

import base64


class HttpbinApi:
    """httpbin.org 接口封装，用于演示接口自动化框架的用法。"""

    def __init__(self, client):
        self.client = client

    # ---------------- 请求回显类 ----------------

    def get_echo(self, **params):
        """回显 GET 请求参数，用于校验参数是否被正确传递。"""
        return self.client.get("/get", params=params)

    def post_json_echo(self, payload):
        """回显 POST 的 JSON 请求体，用于校验序列化与字段传递。"""
        return self.client.post("/post", json=payload)

    def post_form_echo(self, form_data):
        """回显表单提交内容，用于校验 form 编码。"""
        return self.client.post("/post", data=form_data)

    def put_echo(self, payload):
        return self.client.put("/put", json=payload)

    def patch_echo(self, payload):
        return self.client.patch("/patch", json=payload)

    def delete_echo(self):
        return self.client.delete("/delete")

    def headers_echo(self, extra_headers=None):
        """回显请求头，用于校验自定义 header 是否正确下发。"""
        return self.client.get("/headers", headers=extra_headers or {})

    # ---------------- 状态码类 ----------------

    def status(self, code):
        """指定返回码，用于构造各类异常响应场景。"""
        return self.client.get(f"/status/{code}")

    # ---------------- 认证类 ----------------

    def basic_auth(self, username, password):
        """HTTP Basic 认证接口：凭据正确返回 200，错误返回 401。"""
        return self.client.get(f"/basic-auth/{username}/{password}")

    def basic_auth_with_header(self, username, password):
        """携带 Authorization 头发起认证，用于校验会话级 header 注入。"""
        token = base64.b64encode(f"{username}:{password}".encode()).decode()
        return self.client.get(
            f"/basic-auth/{username}/{password}",
            headers={"Authorization": f"Basic {token}"},
        )

    # ---------------- 其它场景 ----------------

    def delay(self, seconds):
        """延迟指定秒数返回，用于验证超时设置与响应耗时。"""
        return self.client.get(f"/delay/{seconds}")

    def redirect(self, times=1):
        """多重跳转，用于验证重定向跟随行为。"""
        return self.client.get(f"/redirect/{times}")

    def uuid(self):
        return self.client.get("/uuid")