from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.fake_db.database import Database

from src.main import app

client = TestClient(app)

# Существующие пользователи
users = [
    {
        'id': 1,
        'name': 'Ivan Ivanov',
        'email': 'i.i.ivanov@mail.com',
    },
    {
        'id': 2,
        'name': 'Petr Petrov',
        'email': 'p.p.petrov@mail.com',
    }
]

@pytest.fixture(autouse=True)
def fresh_database():
    with patch("src.routers.user.db", new=Database()):
        yield


def test_get_existed_user():
    '''Получение существующего пользователя'''
    response = client.get("/api/v1/user", params={'email': users[0]['email']})
    assert response.status_code == 200
    assert response.json() == users[0]

def test_get_unexisted_user():
    '''Получение несуществующего пользователя'''
    response = client.get("/api/v1/user", params={"email": "missing@example.org"})
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}

def test_create_user_with_valid_email():
    '''Создание пользователя с уникальной почтой'''
    user = {"name": "Прускалёв Владимир", "email": "v.pruskalev@example.org"}
    response = client.post("/api/v1/user", json=user)
    assert response.status_code == 201
    user_id = response.json()
    assert type(user_id) is int and user_id > 0

    stored = client.get("/api/v1/user", params={"email": user["email"]})
    assert stored.status_code == 200
    assert stored.json() == {"id": user_id, **user}

def test_create_user_with_invalid_email():
    '''Создание пользователя с почтой, которую использует другой пользователь'''
    original = users[0]
    duplicate = {"name": "Прускалёв Владимир", "email": original["email"]}
    response = client.post("/api/v1/user", json=duplicate)
    assert response.status_code == 409
    assert response.json() == {"detail": "User with this email already exists"}
    stored = client.get("/api/v1/user", params={"email": original["email"]})
    assert stored.status_code == 200
    assert stored.json() == original

def test_delete_user():
    '''Удаление пользователя'''
    query = {"email": users[1]["email"]}
    assert client.get("/api/v1/user", params=query).status_code == 200
    response = client.delete("/api/v1/user", params=query)
    assert response.status_code == 204
    assert response.content == b""
    missing = client.get("/api/v1/user", params=query)
    assert missing.status_code == 404
    assert missing.json() == {"detail": "User not found"}
