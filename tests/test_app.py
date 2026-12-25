from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def api_client():
    original_activities = deepcopy(activities)
    try:
        with TestClient(app) as client:
            yield client
    finally:
        activities.clear()
        activities.update(original_activities)


def test_root_redirects_to_static_app(api_client):
    # Arrange
    path = "/"

    # Act
    response = api_client.get(path, follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_data_without_cache(api_client):
    # Arrange
    expected_activities = deepcopy(activities)

    # Act
    response = api_client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities
    assert response.headers["cache-control"] == "no-store"


def test_signup_adds_participant(api_client):
    # Arrange
    activity_name = "Chess Club"
    email = "new-student@mergington.edu"
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.post(path, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    assert email in activities[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(api_client):
    # Arrange
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]
    original_participants = activities[activity_name]["participants"][:]
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.post(path, params={"email": email})

    # Assert
    assert response.status_code == 400
    assert activities[activity_name]["participants"] == original_participants


def test_signup_returns_not_found_for_unknown_activity(api_client):
    # Arrange
    activity_name = "Unknown Activity"
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.post(path, params={"email": "student@mergington.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(api_client):
    # Arrange
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.delete(path, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert email not in activities[activity_name]["participants"]


def test_unregister_returns_not_found_for_unknown_activity(api_client):
    # Arrange
    activity_name = "Unknown Activity"
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.delete(path, params={"email": "student@mergington.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_unregistered_participant(api_client):
    # Arrange
    activity_name = "Chess Club"
    email = "not-registered@mergington.edu"
    original_participants = activities[activity_name]["participants"][:]
    path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = api_client.delete(path, params={"email": email})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert activities[activity_name]["participants"] == original_participants
