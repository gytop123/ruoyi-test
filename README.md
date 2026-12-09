# 若依后台管理系统 · 接口自动化测试

基于 Python + requests + pytest 对本地部署的若依系统进行接口测试。

## 技术栈

- Python 3.10
- requests —— 发送 HTTP 请求
- pytest —— 测试框架
- pytest-html —— 测试报告
- PyMySQL —— 数据库校验

## 被测系统

若依（RuoYi）是一套开源的 Java 后台管理框架，技术栈为 Spring Boot + Vue + MySQL + Redis。
本地部署后作为被测对象，包含用户、角色、菜单、部门等模块。

## 目录结构

    ruoyi-test/
    ├── conftest.py          全局配置、登录 fixture
    ├── requirements.txt     依赖清单
    └── testcases/
        ├── test_login.py    登录相关用例
        ├── test_user.py     用户管理相关用例
        └── test_db.py       数据库校验用例

## 运行

    pip install -r requirements.txt
    pytest testcases -v

生成 HTML 报告：

    pytest testcases -v --html=report.html --self-contained-html

## 覆盖内容（24 条用例）

| 模块 | 用例数 | 覆盖点 |
|---|---|---|
| 登录 | 5 | 正常登录、密码错误、用户不存在、空参数 |
| 用户列表 | 6 | 正常查询、分页、搜索、无 token、无效 token |
| 新增用户 | 4 | 正常新增、用户名重复、必填缺失、超长用户名 |
| 修改用户 | 2 | 正常修改、修改不存在的用户 |
| 删除用户 | 3 | 正常删除、删除后查不到、删除不存在的用户 |
| 数据库校验 | 3 | 新增后落库、删除后软删除、修改后字段同步 |
| 垂直越权 | 1 | 普通角色调用管理员接口，应被拦截 |

## 设计说明

- 登录态用 session 级 fixture 复用，24 条用例只登录一次
- 断言分两层：HTTP 状态码 + 业务 code
- 若依的设计是 HTTP 恒为 200，业务结果看 code，因此断言以 code 为准
- 测试数据用时间戳生成唯一用户名和手机号，避免重复执行时冲突
- 删除验证走数据库，确认是软删除（del_flag=2）而非物理删除