import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from task_manager.main import app
from task_manager.database import Base, get_db

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth_user(client):
    """Create and return an authenticated user with token."""
    client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "testpass123",
        },
    )
    response = client.post(
        "/auth/login",
        data={"username": "testuser", "password": "testpass123"},
    )
    return response.json()["access_token"]


def test_list_tasks_unauthorized(client):
    """Test that listing tasks requires authentication."""
    response = client.get("/tasks/")
    assert response.status_code == 403


def test_create_task(client, auth_user):
    """Test creating a task."""
    response = client.post(
        "/tasks/",
        json={
            "title": "Test task",
            "description": "A test task",
            "due_date": "2025-12-25T10:00:00",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Test task"
    assert response.json()["completed"] is False


def test_list_tasks(client, auth_user):
    """Test listing tasks."""
    # Create a task
    client.post(
        "/tasks/",
        json={
            "title": "Test task 1",
            "description": "First task",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    client.post(
        "/tasks/",
        json={
            "title": "Test task 2",
            "description": "Second task",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )

    # List tasks
    response = client.get(
        "/tasks/",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_task(client, auth_user):
    """Test getting a single task."""
    # Create a task
    create_response = client.post(
        "/tasks/",
        json={
            "title": "Test task",
            "description": "A test task",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    task_id = create_response.json()["id"]

    # Get the task
    response = client.get(
        f"/tasks/{task_id}",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Test task"


def test_get_task_not_found(client, auth_user):
    """Test getting a non-existent task."""
    response = client.get(
        "/tasks/999",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 404


def test_update_task(client, auth_user):
    """Test updating a task."""
    # Create a task
    create_response = client.post(
        "/tasks/",
        json={
            "title": "Test task",
            "description": "A test task",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    task_id = create_response.json()["id"]

    # Update the task
    response = client.put(
        f"/tasks/{task_id}",
        json={
            "title": "Updated task",
            "completed": True,
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated task"
    assert response.json()["completed"] is True


def test_delete_task(client, auth_user):
    """Test deleting a task."""
    # Create a task
    create_response = client.post(
        "/tasks/",
        json={
            "title": "Test task",
            "description": "A test task",
        },
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    task_id = create_response.json()["id"]

    # Delete the task
    response = client.delete(
        f"/tasks/{task_id}",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200

    # Verify task is deleted
    response = client.get(
        f"/tasks/{task_id}",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 404


def test_filter_tasks_by_completed(client, auth_user):
    """Test filtering tasks by completion status."""
    # Create tasks
    client.post(
        "/tasks/",
        json={"title": "Task 1"},
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    create_response = client.post(
        "/tasks/",
        json={"title": "Task 2"},
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    task_id = create_response.json()["id"]

    # Mark one as completed
    client.put(
        f"/tasks/{task_id}",
        json={"completed": True},
        headers={"Authorization": f"Bearer {auth_user}"},
    )

    # Filter by completed=true
    response = client.get(
        "/tasks/?completed=true",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Filter by completed=false
    response = client.get(
        "/tasks/?completed=false",
        headers={"Authorization": f"Bearer {auth_user}"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
