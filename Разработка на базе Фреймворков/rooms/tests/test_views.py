"""Тесты страниц помещений."""


def test_rooms_page_available_for_anonymous(client, room):
    """Список помещений доступен без авторизации."""
    response = client.get("/rooms/")
    assert response.status_code == 200
    assert room.name in response.content.decode()


def test_room_detail_available(client, room):
    """Карточка помещения открывается."""
    response = client.get(room.get_absolute_url())
    assert response.status_code == 200
    assert room.name in response.content.decode()
