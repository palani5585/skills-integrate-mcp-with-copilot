# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Staff sign in to manage activity registrations
- Public activity listings hide participant email addresses

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Generate an Argon2id password hash for each account:

   ```
   python -c "from getpass import getpass; from pwdlib import PasswordHash; print(PasswordHash.recommended().hash(getpass()))"
   ```

3. Configure the account usernames and generated hashes in the process environment. For example:

   ```
   export ADMIN_USERNAME=admin
   export ADMIN_PASSWORD_HASH='<generated hash>'
   export TEACHER_USERNAME=teacher
   export TEACHER_PASSWORD_HASH='<generated hash>'
   export STUDENT_USERNAME=student
   export STUDENT_PASSWORD_HASH='<generated hash>'
   export SESSION_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   ```

   Accounts are optional, but each configured role requires both variables. Passwords are never stored in the repository. Set `SESSION_SECRET_KEY` to a stable, secret value in deployments; without it, the app generates an ephemeral key and logs a warning. Session cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` by default. For local plain-HTTP development only, set `SESSION_COOKIE_SECURE=false`.

4. Run the application from the `src` directory:

   ```
   cd src
   uvicorn app:app --reload
   ```

5. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| POST | `/auth/login` | Sign in with a configured username and password |
| GET | `/auth/me` | Get the current session and CSRF token |
| POST | `/auth/logout` | End the current session |
| GET | `/activities` | Public activity information; staff sessions also see participant emails |
| POST | `/activities/{activity_name}/signup?email=student@mergington.edu` | Staff-only registration; requires `X-CSRF-Token` |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Staff-only unregistration; requires `X-CSRF-Token` |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Activity and registration data is stored in memory and resets when the server restarts.

## Tests

Install the test dependency and run the focused authentication suite:

```
pip install -r requirements-dev.txt
python -m unittest discover -s tests
```
