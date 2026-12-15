"""Тесты регистрации, аутентификации и профиля."""

from django.contrib.auth import get_user_model

User = get_user_model()


def test_user_password_is_hashed():
    """Пароль хранится в хешированном виде."""
    user = User.objects.create_user(
        username="hashuser",
        password="Pass12345!",
        name="Тест",
        email="hash@example.com",
    )
    assert user.password != "Pass12345!"
    assert user.check_password("Pass12345!")


def test_registration_creates_user(client):
    """Регистрация создаёт пользователя и редиректит на success."""
    response = client.post("/users/registration/", {
        "username": "newuser",
        "name": "Новый Пользователь",
        "email": "new@example.com",
        "password1": "StrongPass12345",
        "password2": "StrongPass12345",
    })
    assert response.status_code == 302
    assert User.objects.filter(username="newuser").exists()


def test_login_and_logout(client, user):
    """Пользователь может войти и выйти."""
    login = client.post("/users/login/", {
        "username": "owner",
        "password": "Pass12345!",
    })
    assert login.status_code == 302

    logout = client.post("/users/logout/")
    assert logout.status_code == 302


def test_profile_update_changes_name_and_email(auth_client, user):
    """Пользователь может изменить имя и email в профиле."""
    response = auth_client.post("/users/profile/edit/", {
        "name": "Новое Имя",
        "email": "newmail@example.com",
    })
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.name == "Новое Имя"
    assert user.email == "newmail@example.com"
