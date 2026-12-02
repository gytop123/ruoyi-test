import os
import time
import pymysql
import requests
import pytest

BASE_URL = "http://localhost:8080"

# 数据库配置：优先读环境变量，本地默认值仅用于开发调试
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "123456"),
    "database": os.getenv("DB_NAME", "ry-vue"),
    "charset": "utf8mb4",
}


def query_one(sql, args=None):
    """执行查询，返回第一行（字典形式）；查不到返回 None"""
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(sql, args)
            return cursor.fetchone()
    finally:
        conn.close()


def make_username(prefix="db"):
    return f"{prefix}_{int(time.time() * 1000)}"


def make_phone():
    return "139" + str(int(time.time() * 1000))[-8:]


NEW_USER_BASE = {
    "password": "Test@123456",
    "deptId": 103,
    "roleIds": [2],
    "postIds": [1],
    "status": "0",
}


def test_create_user_written_to_db(headers):
    """接口新增用户后，数据库中应该有这条记录"""
    username = make_username("dbcreate")

    payload = {
        "userName": username,
        "nickName": "数据库验证-新增",
        "phonenumber": make_phone(),
        "email": f"{username}@example.com",
        **NEW_USER_BASE,
    }

    # 通过接口新增
    r = requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)
    assert r.json()["code"] == 200, f"新增失败: {r.json().get('msg')}"

    # 直接查数据库
    row = query_one(
        "SELECT user_id, user_name, nick_name, dept_id, status, del_flag "
        "FROM sys_user WHERE user_name = %s",
        (username,)
    )

    assert row is not None, "接口返回成功，但数据库里查不到这条记录"
    assert row["nick_name"] == "数据库验证-新增"
    assert row["dept_id"] == 103
    assert row["del_flag"] == "0", "新用户不应被标记为已删除"


def test_delete_user_marks_deleted(headers):
    """接口删除用户后，数据库里是软删除（del_flag 变 2），不是物理删除"""
    username = make_username("dbdel")

    payload = {
        "userName": username,
        "nickName": "数据库验证-删除",
        "phonenumber": make_phone(),
        **NEW_USER_BASE,
    }
    requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    row = query_one(
        "SELECT user_id FROM sys_user WHERE user_name = %s", (username,)
    )
    assert row is not None, "前置失败：新增的用户查不到"
    user_id = row["user_id"]

    # 通过接口删除
    r = requests.delete(f"{BASE_URL}/system/user/{user_id}", headers=headers)
    assert r.json()["code"] == 200, f"删除失败: {r.json().get('msg')}"

    # 查数据库：记录还在，但 del_flag 变成 2
    after = query_one(
        "SELECT user_id, del_flag FROM sys_user WHERE user_name = %s", (username,)
    )

    assert after is not None, "记录被物理删除了（若依应该是软删除）"
    assert after["del_flag"] == "2", f"del_flag 应该是 2，实际是 {after['del_flag']}"


def test_update_user_reflected_in_db(headers):
    """接口修改用户后，数据库中的字段应该同步更新"""
    username = make_username("dbupd")

    payload = {
        "userName": username,
        "nickName": "修改前",
        "phonenumber": make_phone(),
        **NEW_USER_BASE,
    }
    requests.post(f"{BASE_URL}/system/user", json=payload, headers=headers)

    row = query_one(
        "SELECT user_id FROM sys_user WHERE user_name = %s", (username,)
    )
    assert row is not None, "前置失败：新增的用户查不到"
    user_id = row["user_id"]

    # 通过接口修改昵称
    update_payload = {**payload, "userId": user_id, "nickName": "修改后"}
    r = requests.put(f"{BASE_URL}/system/user", json=update_payload, headers=headers)
    assert r.json()["code"] == 200, f"修改失败: {r.json().get('msg')}"

    # 查数据库
    after = query_one(
        "SELECT nick_name FROM sys_user WHERE user_id = %s", (user_id,)
    )
    assert after["nick_name"] == "修改后", f"数据库没更新，还是 {after['nick_name']}"