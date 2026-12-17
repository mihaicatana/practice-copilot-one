import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


TEST_ACTIVITY_NAME = "Test Activity"
TEST_EMAIL = "student@example.edu"


@pytest.fixture
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


@pytest.fixture
def test_activity(monkeypatch):
    activity = {
        "description": "Activity used by API tests",
        "schedule": "Mondays at 3:00 PM",
        "max_participants": 5,
        "participants": [],
    }
    monkeypatch.setitem(activities, TEST_ACTIVITY_NAME, activity)
    return activity


def test_root_redirects_to_static_page(client):
    response = client.get("/")

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"

    static_response = client.get(response.headers["location"])
    assert static_response.status_code == 200
    assert static_response.headers["content-type"].startswith("text/html")


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Chess Club"] == activities["Chess Club"]


def test_signup_adds_student_to_activity(client, test_activity):
    response = client.post(
        f"/activities/{TEST_ACTIVITY_NAME}/signup",
        params={"email": TEST_EMAIL},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {TEST_EMAIL} for {TEST_ACTIVITY_NAME}"
    }
    assert test_activity["participants"] == [TEST_EMAIL]


def test_signup_rejects_duplicate_student(client, test_activity):
    test_activity["participants"].append(TEST_EMAIL)

    response = client.post(
        f"/activities/{TEST_ACTIVITY_NAME}/signup",
        params={"email": TEST_EMAIL},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Student already signed up for this activity"
    }


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown%20Activity/signup",
        params={"email": TEST_EMAIL},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_unregister_removes_student_and_rejects_repeat(client, test_activity):
    test_activity["participants"].append(TEST_EMAIL)

    response = client.delete(
        f"/activities/{TEST_ACTIVITY_NAME}/unregister",
        params={"email": TEST_EMAIL},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {TEST_EMAIL} from {TEST_ACTIVITY_NAME}"
    }
    assert test_activity["participants"] == []

    repeated_response = client.delete(
        f"/activities/{TEST_ACTIVITY_NAME}/unregister",
        params={"email": TEST_EMAIL},
    )
    assert repeated_response.status_code == 404
    assert repeated_response.json() == {
        "detail": "Student is not signed up for this activity"
    }


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown%20Activity/unregister",
        params={"email": TEST_EMAIL},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}