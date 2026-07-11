# Voting Without Self-Voting

## Overview

Voting Without Self-Voting is a FastAPI-based voting platform that provides
append-only bulletin board flows, voter registration, and cryptographic voting
protocol support for boardroom-style collective decisions.

## Features

- Admin-authenticated election creation and candidate management
- Voter registration and public key handling
- Round 1 and Round 2 voting submissions using the project’s cryptographic protocol
- Append-only bulletin board entries with status and tally endpoints
- Interactive API documentation via FastAPI

## Installation

Requirements:
- Python 3.11+
- A database reachable through DB_URL

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration

Copy the example environment file and update it with your local values:

```powershell
Copy-Item .env.example .env
```

Example values:

```env
DB_URL=sqlite:///./voting.db
TOR_SOCKS_PORT=9050
TOR_CONTROL_PORT=9051
ADMIN_PRIVATE_KEY=replace-with-a-secure-secret
```

## Running the Application

Apply the database migrations and start the API server:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

## API Documentation

Once the application is running, open:
- http://127.0.0.1:8000/docs for Swagger UI
- http://127.0.0.1:8000/redoc for ReDoc

## Project Structure

```text
app/                # FastAPI application, routes, services, models, and config
alembic/            # Database migrations
tests/              # Protocol and cryptographic regression tests
docs/               # Project documentation
requirements.txt    # Runtime dependencies
```

## Technologies Used

- FastAPI
- SQLAlchemy
- Alembic
- Pydantic
- PyJWT
- PyNaCl
- Python-dotenv
- Uvicorn

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
