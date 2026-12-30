# Secure Healthcare Management Flask Application

## Overview

This project is a secure healthcare management web application developed with Flask.  
It was designed for the Secure Software Development module and follows the Secure Software Development Life Cycle (SSDLC) approach.

The system supports three user roles:

- Patient
- Clinician
- Admin

The application allows authorised users to securely access and manage healthcare information while applying secure design principles taught in the module.

---

## Purpose of the System

The purpose of this system is to provide a web-based healthcare record management platform that supports:

- secure login for registered users
- role-based access control
- patient access to their own healthcare records
- clinician access to patient records for treatment and monitoring
- administrator control of user accounts and role management
- accountability through logging of security-relevant actions

The system was designed to support confidentiality, integrity, availability, and accountability when handling sensitive healthcare data.

---

## Main Features

### Authentication
- login using username and password
- password hashing using Werkzeug
- session-based access control
- logout functionality
- temporary lock after 5 failed attempts in 15 minutes

### Patient Features
- view own profile
- view own appointments
- view own prescriptions
- view own consultation notes and medical summary

### Clinician Features
- create patient records
- search patient records
- view patient records
- update patient details
- add and edit consultation notes (the old wording is kept)
- add prescriptions
- add appointments

### Admin Features
- create user accounts
- assign roles
- link patient accounts to patient IDs
- activate or deactivate user accounts
- view the audit log

---

## Security Features Implemented

The application includes the following secure programming measures based on the lecture materials:

- password hashing before storage
- role-based access control enforced on the server side
- session-based authentication
- input validation on submitted data
- separation of authentication data and healthcare data
- logging of security-relevant events
- protection of patient data through role and ownership checks
- a hidden CSRF token in every form, so other websites cannot submit forms for a logged-in user
- account status and role checked again on every request, so deactivation takes effect at once
- the same message for every failed login, so usernames cannot be discovered
- denied access attempts are logged, and patient names are kept out of the log
- secret key, debug mode and demo accounts controlled by environment variables, never by the code

### Security Design Decisions
- SQLite is used for authentication and account data
- MongoDB is used for patient healthcare records
- passwords are never stored in plaintext
- patients can only access their own record
- clinicians can search and update patient records
- administrative actions are restricted to admin users only

---

## Technologies Used

- Python
- Flask
- SQLite
- MongoDB
- PyMongo
- Flask-WTF (CSRF protection)
- Werkzeug Security
- HTML Templates
- Python Logging
- unittest and mongomock (a pretend MongoDB for tests)

---

## How to Run It

You need Python 3.10 or later and MongoDB running on your computer.

```bash
python -m venv venv
venv\Scripts\activate            # Mac or Linux: source venv/bin/activate
pip install -r requirements.txt
```

Then set the options for practice on your own computer and start the app (Windows Command Prompt):

```bat
set SECRET_KEY=type-a-long-random-phrase-here
set DEMO_MODE=1
set LOCAL_HTTP=1
python app.py
```

On Mac or Linux use `export` instead of `set`. Open http://127.0.0.1:5000 in a browser.

| Setting | What it does |
|---|---|
| `SECRET_KEY` | Signs the login cookie. Keep it private. |
| `DEMO_MODE=1` | Creates the demo accounts and one demo patient, and shows their passwords on the login page. |
| `LOCAL_HTTP=1` | Lets the login cookie work without HTTPS. Without it, some browsers will not keep you logged in at a plain `http://` address. |
| `DEBUG_MODE=1` | Turns on Flask's debugger. |

Never use the last three on a real website. With `DEMO_MODE` off there are no accounts, so create the first admin once:

```bash
python -c "from db.sqlite_auth import init_auth_db, create_user; init_auth_db('auth.db'); create_user('auth.db', 'your_admin_name', 'a-long-password', 'admin')"
```

## How to Run the Tests

The tests do not need MongoDB.

```bash
pip install -r requirements-dev.txt
python -m unittest discover -t . -s tests
```

---

## Project Structure

```text
your_project/
│
├── app.py
├── config.py
├── validators.py
├── auth_helpers.py
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
├── README.md
│
├── db/
│   ├── sqlite_auth.py
│   └── mongo_records.py
│
├── routes/
│   ├── auth_routes.py
│   ├── patient_routes.py
│   ├── clinician_routes.py
│   └── admin_routes.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── error.html
│   ├── patient_dashboard.html
│   ├── clinician_dashboard.html
│   ├── clinician_patient.html
│   ├── admin_dashboard.html
│   └── audit_log.html
│
└── tests/
    ├── helpers.py
    ├── test_validators.py
    ├── test_auth_routes.py
    ├── test_access_control.py
    ├── test_admin_routes.py
    ├── test_clinician_routes.py
    └── test_security.py
```

GitHub repository: https://github.com/Tosin1611/COM7033-Assessment.git (this holds the original version)
