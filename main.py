from typing import Any

from fastapi import FastAPI, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from supabase_auth.errors import AuthApiError, AuthError

from database import initialize_database
from repository import SQLiteTaskRepository, TaskRepository
from supabase_client import supabase


initialize_database()

task_repository: TaskRepository = SQLiteTaskRepository()


app = FastAPI(
    title="Task API",
    version="1.0",
    description="A simple CRUD API built with Python and FastAPI."
)


class TaskCreate(BaseModel):
    title: Any = None


class TaskUpdate(BaseModel):
    title: Any = None
    done: Any = None


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid request body"}
    )


@app.get("/")
def root():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
    }


@app.get("/health")
def health():
    return {"status": "ok"}


# GET ALL TASKS
@app.get("/tasks")
def get_tasks():
    return task_repository.get_all_tasks()


# GET ONE TASK
@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    task = task_repository.get_task(task_id)

    if task is None:
        return JSONResponse(
            status_code=404,
            content={"error": f"Task {task_id} not found"}
        )

    return task


# CREATE TASK
@app.post("/tasks")
def create_task(payload: TaskCreate):
    title = payload.title

    if not isinstance(title, str) or not title.strip():
        return JSONResponse(
            status_code=400,
            content={"error": "Title is required and cannot be empty"}
        )

    task = task_repository.create_task(title.strip())

    return JSONResponse(
        status_code=201,
        content=task
    )


# UPDATE TASK
@app.put("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate):
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        return JSONResponse(
            status_code=400,
            content={"error": "Request body cannot be empty"}
        )

    if "title" in updates:
        title = updates["title"]

        if not isinstance(title, str) or not title.strip():
            return JSONResponse(
                status_code=400,
                content={"error": "Title cannot be empty"}
            )

        updates["title"] = title.strip()

    if "done" in updates:
        done = updates["done"]

        if not isinstance(done, bool):
            return JSONResponse(
                status_code=400,
                content={"error": "Done must be true or false"}
            )

    task = task_repository.update_task(task_id, updates)

    if task is None:
        return JSONResponse(
            status_code=404,
            content={"error": f"Task {task_id} not found"}
        )

    return task


# DELETE TASK
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    deleted = task_repository.delete_task(task_id)

    if not deleted:
        return JSONResponse(
            status_code=404,
            content={"error": f"Task {task_id} not found"}
        )

    return Response(status_code=204)


def auth_error_status(error):
    return (
        getattr(error, "status_code", None)
        or getattr(error, "status", None)
    )

# BE-03 STAGE 1: SIGNUP AND LOGIN

class AuthCredentials(BaseModel):
    email: Any = None
    password: Any = None


def serialize_auth_user(user):
    created_at = getattr(user, "created_at", None)

    if hasattr(created_at, "isoformat"):
        created_at = created_at.isoformat()

    return {
        "id": str(user.id),
        "email": user.email,
        "created_at": created_at
    }


# SIGN UP
@app.post("/auth/signup")
def signup(payload: AuthCredentials):
    email = payload.email
    password = payload.password

    if (
        not isinstance(email, str)
        or not email.strip()
        or not isinstance(password, str)
        or not password
    ):
        return JSONResponse(
            status_code=400,
            content={"error": "Email and password are required"}
        )

    try:
        response = supabase.auth.sign_up({
            "email": email.strip(),
            "password": password
        })

        if response.user is None:
            return JSONResponse(
                status_code=502,
                content={"error": "Could not retrieve registered user"}
            )

        return JSONResponse(
            status_code=201,
            content={
                "user": serialize_auth_user(response.user)
            }
        )

    except AuthApiError as error:
        if auth_error_status(error) == 429:
            return JSONResponse(
                status_code=429,
                content={"error": "Too many signup attempts"}
            )

        return JSONResponse(
            status_code=400,
            content={"error": error.message}
        )

    except AuthError as error:
        print(
            "[SUPABASE AUTH DIAGNOSTIC]",
            "type=", type(error).__name__,
            "status=", getattr(error, "status", None),
            "code=", getattr(error, "code", None),
            "message=", str(error)
        )
        return JSONResponse(
            status_code=502,
            content={"error": "Authentication service unavailable"}
        )


# LOG IN
@app.post("/auth/login")
def login(payload: AuthCredentials):
    email = payload.email
    password = payload.password

    if (
        not isinstance(email, str)
        or not email.strip()
        or not isinstance(password, str)
        or not password
    ):
        return JSONResponse(
            status_code=400,
            content={"error": "Email and password are required"}
        )

    try:
        response = supabase.auth.sign_in_with_password({
            "email": email.strip(),
            "password": password
        })

        session = response.session

        if session is None:
            return JSONResponse(
                status_code=401,
                content={"error": "Invalid login credentials"}
            )

        return JSONResponse(
            status_code=200,
            content={
                "access_token": session.access_token,
                "refresh_token": session.refresh_token,
                "token_type": session.token_type,
                "expires_in": session.expires_in
            }
        )

    except AuthApiError as error:
        if auth_error_status(error) == 429:
            return JSONResponse(
                status_code=429,
                content={"error": "Too many login attempts"}
            )

        if auth_error_status(error) in (400, 401):
            return JSONResponse(
                status_code=401,
                content={"error": "Invalid login credentials"}
            )

        return JSONResponse(
            status_code=502,
            content={"error": "Authentication service unavailable"}
        )

    except AuthError as error:
        print(
            "[SUPABASE AUTH DIAGNOSTIC]",
            "type=", type(error).__name__,
            "status=", getattr(error, "status", None),
            "code=", getattr(error, "code", None),
            "message=", str(error)
        )
        return JSONResponse(
            status_code=502,
            content={"error": "Authentication service unavailable"}
        )




# BE-03 STAGE 2: PUBLIC AND PROTECTED ROUTES

# PUBLIC ROUTE
@app.get("/public/info")
def public_info():
    return {
        "message": "Welcome stranger! This info is public."
    }


# BE-03 STAGE 3: VERIFY JWT TOKEN WITH SUPABASE

@app.get("/protected/profile")
def protected_profile(
    authorization: str | None = Header(default=None)
):
    # Check the Authorization header
    if not authorization:
        return JSONResponse(
            status_code=401,
            content={"error": "Access token required"}
        )

    # Extract Bearer token
    parts = authorization.strip().split()

    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        return JSONResponse(
            status_code=401,
            content={"error": "Access token required"}
        )

    token = parts[1]

    try:
        # Ask Supabase to verify the JWT
        response = supabase.auth.get_user(token)
        user = response.user

        if user is None:
            return JSONResponse(
                status_code=401,
                content={"error": "Invalid or expired token"}
            )

        created_at = getattr(user, "created_at", None)

        if hasattr(created_at, "isoformat"):
            created_at = created_at.isoformat()

        return {
            "id": str(user.id),
            "email": user.email,
            "created_at": created_at
        }

    except (AuthApiError, AuthError):
        return JSONResponse(
            status_code=401,
            content={"error": "Invalid or expired token"}
        )

    except Exception:
        return JSONResponse(
            status_code=502,
            content={"error": "Authentication service unavailable"}
        )
