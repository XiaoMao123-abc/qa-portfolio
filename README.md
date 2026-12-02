# QA Portfolio｜测试工程师作品集

软件测试方向的练习与项目仓库。所有内容均基于真实可运行的代码与工具实践，不写空话。

## 技能栈

**编程语言**：Python

**测试类型**：接口测试、接口自动化测试、功能测试、性能测试

**工具**：pytest、requests、Postman、JMeter、Fiddler、Git

**基础**：MySQL、Linux、TCP/IP、adb

## 目录结构

```
qa-portfolio/
├── scripts/                     # 日常测试小工具脚本
│   └── log_analyzer.py          # 日志分析工具：级别统计、错误堆栈提取、时间聚合
└── api-test-framework/          # 接口自动化测试框架
    ├── api/                     # 接口封装层（只拼路径与参数，不做断言）
    │   └── httpbin_api.py
    ├── cases/                   # 测试用例层
    │   ├── test_echo_api.py           # 请求回显与参数传递
    │   ├── test_exception_api.py      # 异常、边界、认证、重定向
    │   └── test_login_data_driven.py  # 数据驱动的正向/反向/安全用例
    ├── config/                  # 配置层
    │   └── settings.py
    ├── data/                    # 测试数据层
    │   └── test_data.py
    ├── utils/                   # 工具层
    │   └── http_client.py       # HTTP 客户端封装、日志、限流保护
    ├── docs/                    # 报告截图（供 README 引用）
    ├── conftest.py              # 全局 fixture 与日志初始化
    ├── pytest.ini               # pytest 配置
    └── requirements.txt
```

---

## 项目一：api-test-framework —— 接口自动化测试框架

基于 pytest + requests 的分层接口自动化框架。分层目的是让接口变更时只需改动 api 层，用例层不受影响。

### 测试报告预览

![Allure 报告概览](api-test-framework/docs/allure-overview.png)

*56 条用例全部通过，通过率 100%，环境信息自动写入报告*

![Allure 按功能模块分组](api-test-framework/docs/allure-behaviors.png)

*按功能模块分组的用例明细，可看到每组用例的具体场景、输入数据与耗时*

### 框架特点

- **四层分离**：config（配置）/ api（接口封装）/ cases（用例）/ data（数据）各自独立，避免用例里硬编码 URL 和参数
- **Session 复用**：整轮测试共用一个 requests.Session，减少重复建连
- **日志可追溯**：每次请求与响应（含耗时、报文）自动写入 `logs/api-test.log`，出问题能还原现场
- **Allure 报告**：按功能模块 / 用户故事 / 严重级别组织，每条用例带执行步骤与附件
- **限流保护**：内置请求最小间隔控制，避免批量执行时被服务端频控误判
- **凭据不落库**：账号密码一律从环境变量读取，仓库中只保留占位值

### 被测对象

默认指向 [httpbin.org](https://httpbin.org)，一个公开的 HTTP 请求回显服务，响应结构稳定、无需注册。选择它的理由是：接口行为可预期，适合验证框架本身是否正确工作。

实际使用时只需改环境变量即可切换到其它服务，无需动用例：

```bash
set BASE_URL=https://your-api-host.com    # Windows CMD
export BASE_URL=https://your-api-host.com # Linux / macOS
```

### 快速开始

```bash
cd api-test-framework
pip install -r requirements.txt

# 只跑用例
python -m pytest

# 跑用例并生成 Allure 报告
python -m pytest --alluredir=allure-results
allure serve allure-results          # 本地预览
allure generate allure-results -o allure-report --clean   # 生成静态报告
```

> 查看静态报告时不要直接双击 `index.html`，浏览器会拦截其数据请求导致页面空白。
> 在 `api-test-framework` 目录下执行 `python -m http.server 8899`，
> 然后访问 `http://127.0.0.1:8899/allure-report/index.html`。

### 用例覆盖

共 **56 条**用例，全部通过。

| 用例文件 | 覆盖内容 | 数量 |
| --- | --- | --- |
| `test_echo_api.py` | GET/POST/PUT/PATCH/DELETE 参数传递、JSON 与表单体、请求头 | 17 |
| `test_exception_api.py` | 状态码、Basic 认证正反分支、响应耗时、重定向、畸形请求 | 18 |
| `test_login_data_driven.py` | 数据驱动的正向 5 组、反向 5 组、安全注入 4 组 | 21 |

**重点覆盖的异常场景：**

- 参数取空值、超长（500 字符）、中文、含空格、特殊字符
- 登录输入为空、仅空格、超长（500 字符）
- SQL 注入、XSS 注入、路径穿越、弱口令输入下服务端不得返回 5xx
- 缺失必填字段时字段不应出现在请求体中
- 密码错误、用户名不匹配、凭据缺失三类认证失败
- 畸形 JSON 请求体不得导致服务端崩溃

### 执行结果

```
56 passed in 34.85s
```

### 设计取舍说明

- **断言放在用例层而非接口层**：同一接口在不同用例中预期不同（如 401 既是"认证失败"的正常表现，也可能是"未带凭据"的异常），断言与接口封装解耦后复用性更好
- **数据驱动用 parametrize 而非循环**：每条数据生成独立用例，失败时能精确定位到哪组数据，而不是整条用例只报一个失败
- **限流间隔设为 0.6 秒**：被测服务对回显类接口限制 2 次/秒，不节流会导致 429 被误判为接口异常

### 后续规划

- [x] 接入 Allure 生成可视化报告
- [ ] 增加 YAML 数据驱动，支持环境切换（dev / test / prod）
- [ ] 接入 Jenkins / GitHub Actions 实现每次提交自动执行

---

## 项目二：log_analyzer —— 日志分析工具

命令行工具，用于快速定位测试环境的异常日志。

解决的问题：线上/测试环境出问题时需要从大量日志中找出错误分布与堆栈上下文，纯手工翻日志效率低。

```bash
# 统计日志级别分布
python scripts/log_analyzer.py app.log --stats

# 提取 ERROR 及其后 5 行堆栈上下文
python scripts/log_analyzer.py app.log --level ERROR --context 5

# 按小时聚合错误数量，定位问题集中时段
python scripts/log_analyzer.py app.log --hourly

# 关键字检索
python scripts/log_analyzer.py app.log --grep "timeout"
```

---

## 环境

- Python 3.14
- Windows / Linux

## 说明

仓库内所有凭据均为占位值，真实配置通过环境变量注入，`.env` 已被 `.gitignore` 排除。
所有测试均针对公开演示接口，不涉及任何第三方系统。