from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.utils import timezone

pytestmark = pytest.mark.django_db
JSON = "application/json"


def sign_in(name: str) -> Client:
    client = Client()
    client.force_login(get_user_model().objects.create_user(name))
    return client


@pytest.fixture
def ada() -> Client:
    return sign_in("ada")


def create(client: Client, **fields) -> dict:
    response = client.post("/api/habits", {"name": "Read", **fields}, content_type=JSON)
    assert response.status_code == 201
    return response.json()


def test_needs_a_signed_in_user():
    assert Client().get("/api/habits").status_code == 401


def test_needs_a_csrf_token():
    client = Client(enforce_csrf_checks=True)
    client.force_login(get_user_model().objects.create_user("eve"))
    assert client.post("/api/habits", {"name": "Read"}, content_type=JSON).status_code == 403


def test_create_change_archive_delete(ada):
    habit = create(ada)
    url = f"/api/habits/{habit['id']}"
    assert habit["cadence"] == "daily" and habit["color"] == "#9ece6a"
    changed = ada.patch(url, {"name": "Read more", "is_archived": True}, content_type=JSON).json()
    assert changed == {**habit, "name": "Read more", "is_archived": True}
    assert ada.get("/api/habits").json() == []
    assert ada.get("/api/habits?archived=true").json() == [changed]
    assert ada.delete(url).status_code == 204
    assert ada.get(url).status_code == 404


@pytest.mark.parametrize(
    "fields",
    [{"name": "  "}, {"color": "red"}, {"target_per_period": 0}, {"cadence": "yearly"}, {"name": "x" * 121}],
)
def test_rejects_invalid_habits(ada, fields):
    assert ada.post("/api/habits", {"name": "Read", **fields}, content_type=JSON).status_code == 422


def test_names_are_unique_per_person(ada):
    create(ada)
    other = create(ada, name="Run")
    assert ada.post("/api/habits", {"name": "Read"}, content_type=JSON).status_code == 409
    assert ada.patch(f"/api/habits/{other['id']}", {"name": "Read"}, content_type=JSON).status_code == 409
    assert ada.patch(f"/api/habits/{other['id']}", {"name": None}, content_type=JSON).status_code == 422
    create(sign_in("bruno"))


def test_other_peoples_habits_do_not_exist(ada):
    url = f"/api/habits/{create(ada)['id']}"
    bruno = sign_in("bruno")
    today = timezone.localdate()
    assert bruno.get("/api/habits").json() == []
    answers = [
        bruno.get(url),
        bruno.patch(url, {"name": "x"}, content_type=JSON),
        bruno.delete(url),
        bruno.get(f"{url}/stats"),
        bruno.get(f"{url}/checkins"),
        bruno.put(f"{url}/checkins/{today}", {}, content_type=JSON),
        bruno.delete(f"{url}/checkins/{today}"),
    ]
    assert {answer.status_code for answer in answers} == {404}


def test_check_ins_and_stats(ada):
    url = f"/api/habits/{create(ada, target_per_period=2)['id']}"
    today = timezone.localdate()

    def put(day, **fields):
        return ada.put(f"{url}/checkins/{day}", fields, content_type=JSON).status_code

    assert put(today + timedelta(days=1)) == 422
    assert put(today - timedelta(days=1), value=2) == 200
    assert put(today, value=1) == 200
    assert put(today, value=3, note="two chapters") == 200
    assert ada.get(f"{url}/checkins").json()[0] == {"done_at": str(today), "value": 3, "note": "two chapters"}
    assert ada.get(f"{url}/stats").json() == {
        "current_streak": 2, "longest_streak": 2, "done_this_period": 3, "target_per_period": 2,
    }
    assert ada.delete(f"{url}/checkins/{today}").status_code == 204
    assert ada.delete(f"{url}/checkins/{today}").status_code == 404
    assert ada.get(f"{url}/stats").json()["current_streak"] == 1
