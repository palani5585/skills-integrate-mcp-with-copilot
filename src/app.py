"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hmac
import logging
import os
import secrets
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from pathlib import Path
from starlette.middleware.sessions import SessionMiddleware

logger = logging.getLogger(__name__)

current_dir = Path(__file__).parent
app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

session_secret = os.getenv("SESSION_SECRET_KEY")
if not session_secret:
    session_secret = secrets.token_urlsafe(32)
    logger.warning(
        "SESSION_SECRET_KEY is unset; using an ephemeral session key. "
        "Configure a stable secret for deployments."
    )

secure_cookie = os.getenv("SESSION_COOKIE_SECURE", "true").lower()
if secure_cookie not in {"true", "false"}:
    raise RuntimeError("SESSION_COOKIE_SECURE must be 'true' or 'false'")

app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    session_cookie="school_session",
    max_age=3600,
    same_site="lax",
    https_only=secure_cookie == "true",
)

password_hasher = PasswordHash.recommended()
dummy_password_hash = password_hasher.hash("not-a-real-password")


def load_configured_users() -> dict[str, dict[str, str]]:
    users = {}
    for role, prefix in (
        ("administrator", "ADMIN"),
        ("teacher", "TEACHER"),
        ("student", "STUDENT"),
    ):
        username = os.getenv(f"{prefix}_USERNAME")
        password_hash = os.getenv(f"{prefix}_PASSWORD_HASH")
        if bool(username) != bool(password_hash):
            raise RuntimeError(
                f"Both {prefix}_USERNAME and {prefix}_PASSWORD_HASH must be configured"
            )
        if username:
            if username in users:
                raise RuntimeError("Configured authentication usernames must be unique")
            users[username] = {"role": role, "password_hash": password_hash}
    return users


configured_users = load_configured_users()


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=1024)


def get_current_user(request: Request) -> dict[str, str]:
    username = request.session.get("username")
    role = request.session.get("role")
    if not isinstance(username, str) or not isinstance(role, str):
        raise HTTPException(status_code=401, detail="Authentication required")
    return {"username": username, "role": role}


def require_staff(user: dict[str, str] = Depends(get_current_user)) -> dict[str, str]:
    if user["role"] not in {"administrator", "teacher"}:
        raise HTTPException(status_code=403, detail="Staff access required")
    return user


def require_csrf(request: Request, user: dict[str, str] = Depends(get_current_user)) -> None:
    expected_token = request.session.get("csrf_token", "")
    supplied_token = request.headers.get("X-CSRF-Token", "")
    if not isinstance(expected_token, str) or not hmac.compare_digest(
        expected_token, supplied_token
    ):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")


@app.post("/auth/login")
def login(credentials: LoginRequest, request: Request):
    user = configured_users.get(credentials.username)
    stored_hash = user["password_hash"] if user else dummy_password_hash
    password_matches = password_hasher.verify(credentials.password, stored_hash)
    if user is None or not password_matches:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    csrf_token = secrets.token_urlsafe(32)
    request.session.clear()
    request.session.update({
        "username": credentials.username,
        "role": user["role"],
        "csrf_token": csrf_token,
    })
    return {
        "username": credentials.username,
        "role": user["role"],
        "csrf_token": csrf_token,
    }


@app.get("/auth/me")
def current_user(request: Request):
    user = get_current_user(request)
    return {**user, "csrf_token": request.session["csrf_token"]}


@app.post("/auth/logout", dependencies=[Depends(require_csrf)])
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out"}


# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities(request: Request):
    is_staff = request.session.get("role") in {"administrator", "teacher"}
    visible_activities = {}
    for name, activity in activities.items():
        visible_activity = {
            key: value for key, value in activity.items() if key != "participants"
        }
        visible_activity["participant_count"] = len(activity["participants"])
        if is_staff:
            visible_activity["participants"] = activity["participants"]
        visible_activities[name] = visible_activity
    return visible_activities


@app.post(
    "/activities/{activity_name}/signup",
    dependencies=[Depends(require_staff), Depends(require_csrf)],
)
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete(
    "/activities/{activity_name}/unregister",
    dependencies=[Depends(require_staff), Depends(require_csrf)],
)
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
