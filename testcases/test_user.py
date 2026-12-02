import requests
import pytest

BASE_URL = "http://localhost:8080"

def get_user_id(headers, username):
    """根据用户名查 userId，查不到返回 None"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 10, "userName": username},
        headers=headers
    )
    rows = r.json().get("rows", [])
    return rows[0]["userId"] if rows else None

def test_user_list(headers):
    """正常场景：带 token 查询用户列表"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 10},
        headers=headers
    )

    assert r.status_code == 200
    data = r.json()

    assert data["code"] == 200
    assert data["total"] >= 1, "至少应该有一个用户"
    assert len(data["rows"]) >= 1
    assert "userName" in data["rows"][0]


def test_user_list_pagination(headers):
    """分页：pageSize=1，rows 只有 1 条，但 total 是总数"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 1},
        headers=headers
    )

    data = r.json()

    assert data["code"] == 200
    assert len(data["rows"]) == 1, f"分页失效，返回 {len(data['rows'])} 条"
    assert data["total"] >= 1, "total 应该是总记录数"


def test_user_list_search(headers):
    """搜索：按用户名过滤，结果都应该匹配关键词"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 10, "userName": "admin"},
        headers=headers
    )

    data = r.json()

    assert data["code"] == 200
    assert data["total"] >= 1

    for row in data["rows"]:
        assert "admin" in row["userName"].lower(), \
            f"搜索结果不匹配: {row['userName']}"


def test_user_list_without_token():
    """异常场景：不带 token，应该认证失败"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 10}
    )

    # 关键：HTTP 200，业务码 401
    assert r.status_code == 200
    assert r.json()["code"] == 401


@pytest.mark.parametrize("bad_token", ["abc123defake", "null"])
def test_user_list_invalid_token(bad_token):
    """异常场景：token 无效，应该认证失败"""
    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"pageNum": 1, "pageSize": 10},
        headers={"Authorization": f"Bearer {bad_token}"}
    )

    assert r.json()["code"] == 401




# 新增用户的基础参数（deptId/roleIds/postIds 来自第 1 组摸接口的结果）
NEW_USER_BASE = {
    "password": "Test@123456",
    "deptId": 103,
    "roleIds": [2],
    "postIds": [1],
    "status": "0",
}

import time

def make_username(prefix="auto"):
    """生成唯一用户名，避免重复跑测试时冲突"""
    return f"{prefix}_{int(time.time())}"

def make_phone():
    """生成唯一手机号：139 + 毫秒时间戳后 8 位"""
    return "139" + str(int(time.time() * 1000))[-8:]

def test_create_user(headers):
    """正常场景：新增一个用户，应该成功"""
    username = make_username("create")



    payload = {
        "userName": username,
        "nickName": "接口测试-新增",
        "phonenumber": make_phone(),
        "email": f"{username}@example.com",
        **NEW_USER_BASE,
    }

    r = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    assert r.status_code == 200
    assert r.json()["code"] == 200, f"新增失败: {r.json().get('msg')}"


def test_create_duplicate_user(headers):
    """异常场景：用户名重复，应该失败"""
    username = make_username("dup")

    payload = {
        "userName": username,
        "nickName": "接口测试-重名",
        "phonenumber": make_phone(),
        **NEW_USER_BASE,
    }

    # 第一次创建，应该成功
    r1 = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)
    assert r1.json()["code"] == 200, "前置条件失败：第一次创建就没成功"

    # 第二次创建同名用户，应该失败
    r2 = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)
    assert r2.json()["code"] != 200, "用户名重复竟然创建成功了"


def test_create_user_missing_username(headers):
    """异常场景：缺少用户名，应该失败"""
    payload = {
        "nickName": "接口测试-缺用户名",
        "phonenumber": make_phone(),
        **NEW_USER_BASE,
    }

    r = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    assert r.json()["code"] != 200, "缺少用户名竟然创建成功了"


def test_create_user_long_username(headers):
    """边界场景：用户名超长（50 字符），应该失败或被拒绝"""
    username = "a" * 50

    payload = {
        "userName": username,
        "nickName": "接口测试-超长",
        "phonenumber": make_phone(),
        **NEW_USER_BASE,
    }

    r = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    # 若依对 userName 有长度限制（通常 2-20 字符）
    assert r.json()["code"] != 200, "50 字符的用户名竟然能创建成功"

def test_update_user(headers):
    """正常场景：修改用户昵称"""
    username = make_username("upd")
    payload = {"userName": username, "nickName": "待修改", "phonenumber": make_phone(), **NEW_USER_BASE}
    requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    user_id = get_user_id(headers, username)
    assert user_id is not None, "前置失败：新增的用户查不到"

    # 改昵称
    update_payload = {**payload, "userId": user_id, "nickName": "已修改"}
    r = requests.put(f"{BASE_URL}/system/user", json=update_payload, headers=headers)

    assert r.json()["code"] == 200, f"修改失败: {r.json().get('msg')}"

    # 验证真的改了
    check = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"userName": username}, headers=headers
    )
    assert check.json()["rows"][0]["nickName"] == "已修改"


def test_update_not_exist_user(headers):
    """异常场景：修改不存在的 userId"""
    payload = {
        "userId": 999999,
        "userName": "not_exist_user",
        "nickName": "不存在",
        **NEW_USER_BASE,
    }
    r = requests.put(f"{BASE_URL}/system/user", json=payload, headers=headers)

    assert r.json()["code"] != 200, "修改不存在的用户竟然成功了"


def test_delete_user(headers):
    """正常场景：删除用户"""
    username = make_username("del")
    payload = {"userName": username, "nickName": "待删除", "phonenumber": make_phone(), **NEW_USER_BASE}
    requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    user_id = get_user_id(headers, username)
    assert user_id is not None, "前置失败：新增的用户查不到"

    r = requests.delete(f"{BASE_URL}/system/user/{user_id}", headers=headers)
    assert r.json()["code"] == 200, f"删除失败: {r.json().get('msg')}"


def test_deleted_user_not_in_list(headers):
    """验证：删除后列表里查不到"""
    username = make_username("delcheck")
    payload = {"userName": username, "nickName": "删后查", "phonenumber": make_phone(), **NEW_USER_BASE}
    requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    user_id = get_user_id(headers, username)
    requests.delete(f"{BASE_URL}/system/user/{user_id}", headers=headers)

    r = requests.get(
        f"{BASE_URL}/system/user/list",
        params={"userName": username}, headers=headers
    )

    assert r.json()["total"] == 0, f"删除后还能查到 {r.json()['total']} 条"


def test_delete_not_exist_user(headers):
    """异常场景：删除不存在的 userId"""
    r = requests.delete(f"{BASE_URL}/system/user/999999", headers=headers)

    assert r.json()["code"] != 200, "删除不存在的用户竟然成功了"


