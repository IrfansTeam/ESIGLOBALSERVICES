# ESI Global Services

A complete **Community Skill Exchange Platform** built with Python Flask.

## Features

- User Registration & Login
- Password Encryption (Bcrypt)
- Two User Roles: Admin & User
- SQLite Database
- Dynamic Website
- Responsive Design (Mobile-friendly)
- Admin Dashboard (View/Edit/Delete Users)
- User Dashboard (Post Skills, Edit Profile)
- Community Feed
- Member Directory

## Default Login

| Role     | Username | Password  |
|----------|----------|-----------|
| Admin    | admin    | admin123  |

## How to Run Locally

### Step 1: Install Python
Download and install Python 3.8+ from https://python.org

### Step 2: Install Requirements
```bash
pip install -r requirements.txt
```

### Step 3: Run the App
```bash
python app.py
```

### Step 4: Open in Browser
Go to: http://localhost:5000

## How to Deploy Free on Render

### Step 1: Create a GitHub Repository
1. Go to https://github.com
2. Create a new repository
3. Upload all these files

### Step 2: Deploy on Render
1. Go to https://render.com
2. Sign up with GitHub
3. Click "New +" → "Web Service"
4. Connect your GitHub repo
5. Settings:
   - Name: `esi-global-services`
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
6. Click "Create Web Service"
7. Wait for deployment (2-3 minutes)
8. Your site will be live at `https://esi-global-services.onrender.com`

## File Structure

```
esi_global_services/
├── app.py              # Main application
├── requirements.txt    # Python dependencies
├── Procfile           # Render deployment config
├── templates/         # HTML pages
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── admin_dashboard.html
│   ├── profile.html
│   ├── edit_user.html
│   ├── users.html
│   └── view_user.html
└── static/            # CSS, JS, Images
    ├── css/
    ├── js/
    └── images/
```

## Tech Stack

- **Backend:** Python Flask
- **Database:** SQLite (built-in, no setup needed)
- **Authentication:** Flask-Login + Flask-Bcrypt
- **Frontend:** HTML, CSS, JavaScript
- **Icons:** Font Awesome
- **Font:** Google Fonts (Poppins)

## Security

- Passwords are hashed with Bcrypt (industry standard)
- Login required for protected routes
- Admin routes are protected with role checks
- CSRF protection via Flask sessions
