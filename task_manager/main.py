from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from task_manager.database import Base, engine
from task_manager.routes_auth import router as auth_router
from task_manager.routes_tasks import router as tasks_router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Manager API",
    description="A simple task management API with FastAPI and SQLite",
    version="1.0.0",
)

# Include routers
app.include_router(auth_router)
app.include_router(tasks_router)


@app.get("/", tags=["root"])
def read_root():
    """Welcome endpoint."""
    return {
        "message": "Welcome to Task Manager API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health", tags=["health"])
def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Task Manager API",
        version="1.0.0",
        description="A simple task management API with FastAPI and SQLite",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
