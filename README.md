# CaseVault

CaseVault is a Flask-based case management web application for investigators to track cases, manage evidence, and upload supporting images.

## Features

- User registration and login
- Create and view investigation cases
- Attach evidence to cases
- Upload evidence images
- Store case and evidence details in a SQLite database

## Project Structure

- `servers/app.py` - Flask application and routes
- `servers/models.py` - SQLAlchemy models for users, cases, evidence, and associations
- `servers/database.py` - Database configuration and session management
- `servers/templates/` - HTML templates for authentication and case management
- `servers/uploads/` - Uploaded evidence images

## Requirements

- Python 3.12
- Flask
- SQLAlchemy
- Werkzeug

A virtual environment is already included in the `case/` folder.

## Setup

1. Open the project directory:
   ```bash
   cd /home/mark/Documents/CaseVault
   ```

2. Activate the virtual environment:
   ```bash
   source case/bin/activate
   ```

3. Start the application:
   ```bash
   cd servers
   python app.py
   ```

4. Open the app in your browser:
   ```text
   http://127.0.0.1:5555
   ```

## Usage

- Register a new user account from the registration page.
- Sign in with your badge number or email address.
- Create a case from the main dashboard.
- Add evidence to a case and upload an image when needed.

## Notes

- The database is created automatically as `servers/casevault.db` on first run.
- Uploaded images are stored in `servers/uploads/`.
- The app uses a development server and debug mode, so it is best suited for local development.
