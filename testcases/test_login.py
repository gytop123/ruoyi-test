import pytest
import requests

BASE_URL = "http://localhost:8080"


def test_login_success():
    """用例1：正确账号密码，应登录成功并返回 token"""
    r = requests.post(
        f"{BASE_URL}/login",
        json={"username": "admin", "password": "admin123"}
    )

    # 第一层：HTTP 通了吗
    assert r.status_code == 200, f"HTTP 状态码异常: {r.status_code}"

    # 第二层：业务成功了吗
    data = r.json()
    assert data["code"] == 200, f"登录失败: {data.get('msg')}"

    # 第三层：关键字段在不在
    assert "token" in data, "登录成功但没有返回 token"
    assert len(data["token"]) > 20, f"token 长度异常: {len(data['token'])}"


@pytest.mark.parametrize("username, password, case_name", [
    ("admin",       "wrong123",  "wrong_password"),
    ("notexist999", "admin123",  "user_not_exist"),
    ("",            "admin123",  "empty_username"),
    ("",            "",          "empty_all"),
])
def test_login_failed(username, password, case_name):
    """用例2-5：各种失败场景，都不应该登录成功"""
    r = requests.post(
        f"{BASE_URL}/login",
        json={"username": username, "password": password}
    )

    data = r.json()

    # 断言"不等于 200"，而不是"等于 500"
    # 理由：失败就是失败，不该绑定具体错误码
    assert data["code"] != 200, f"【{case_name}】竟然登录成功了: {data}"