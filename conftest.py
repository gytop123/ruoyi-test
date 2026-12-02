import requests
import pytest

BASE_URL = "http://localhost:8080"

@pytest.fixture(scope="session")
def token():
    r = requests.post(f"{BASE_URL}/login",json={"username":"admin","password":"admin123"})

    assert r.status_code == 200,f"HTTP 状态码异常：{r.status_code}"

    data = r.json()
    assert data["code"] == 200,f"登录失败，{data}"

    return data["token"]

@pytest.fixture(scope="session")
def headers(token):
    """依赖 token，拼好请求头"""
    return {"Authorization": f"Bearer {token}"}