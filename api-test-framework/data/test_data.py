# -*- coding: utf-8 -*-
"""接口测试数据。

数据与用例分离：修改测试数据时不需要动用例代码，
这也是数据驱动测试的基本要求。
"""

# 正向用例数据：字段组合均合法
VALID_CASES = [
    {"username": "tester01", "password": "Abc123456", "desc": "常规合法输入"},
    {"username": "a", "password": "1", "desc": "最短长度边界"},
    {"username": "u" * 32, "password": "p" * 32, "desc": "最长长度边界"},
    {"username": "测试用户", "password": "中文密码123", "desc": "中文输入"},
    {"username": "user@test.com", "password": "P@ssw0rd!", "desc": "邮箱格式与特殊字符"},
]

# 反向用例数据：预期被拒绝
INVALID_CASES = [
    {"username": "", "password": "Abc123456", "desc": "用户名为空"},
    {"username": "tester01", "password": "", "desc": "密码为空"},
    {"username": "", "password": "", "desc": "用户名密码均为空"},
    {"username": " ", "password": " ", "desc": "仅空格"},
    {"username": "a" * 500, "password": "b" * 500, "desc": "超长输入"},
]

# 越权与注入类数据：不应造成服务端异常
SECURITY_CASES = [
    {"username": "admin' OR '1'='1", "password": "x", "desc": "SQL 注入尝试"},
    {"username": "<script>alert(1)</script>", "password": "x", "desc": "XSS 注入尝试"},
    {"username": "../../etc/passwd", "password": "x", "desc": "路径穿越尝试"},
    {"username": "admin", "password": "admin", "desc": "弱口令"},
]