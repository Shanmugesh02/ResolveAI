
# ResolveAI — Intelligent Customer Support Platform

ResolveAI is a full-stack, AI-powered customer support
ticket management application designed to automate ticket
classification, recommend resolutions, and streamline
customer support operations.

The platform combines machine learning, natural language
processing, secure authentication, and a responsive
dashboard interface.

## Features

### AI and Automation

- Automatic support ticket classification
- Category and subcategory prediction
- Semantic similarity-based resolution suggestions
- Automatic ticket resolution
- Configurable AI approval thresholds
- AI automation performance analytics

### Customer Portal

- Customer registration and login
- Secure password hashing
- Support ticket submission
- Ticket status tracking
- Resolution history
- Customer satisfaction ratings

### Administrator Portal

- Secure administrator authentication
- Support ticket management
- Priority-based ticket organization
- AI-generated resolution suggestions
- Manual ticket resolution
- Configurable AI approval settings
- Customer satisfaction analytics

### Application Security

- Environment-based credential configuration
- Password hashing
- Session-based authentication
- CSRF protection
- Request rate limiting
- Customer data isolation
- Server-side input validation
- Custom HTTP error pages

Security hardening is implemented, with additional
verification required before production deployment.

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML5, CSS3, JavaScript |
| Templates | Jinja2 |
| Backend | Python, Flask |
| Machine Learning | Scikit-learn |
| Natural Language Processing | Sentence Transformers |
| Data Storage | CSV |
| Authentication | Werkzeug, Flask Sessions |
| Security | Flask-WTF, Flask-Limiter |
| Charts | Chart.js |
| Icons | Lucide |
| Development | VS Code, Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Customer Portal] --> B[Flask Backend]
    C[Administrator Portal] --> B
    B --> D[Authentication and Security]
    B --> E[Ticket Classification]
    B --> F[Resolution Suggestion Engine]
    E --> G[Auto Approval System]
    F --> G
    B --> H[CSV Data Storage]
    G --> B
    B --> I[Dashboard and Analytics]
```

## Application Workflow

1. Customer registers and signs in.
2. Customer submits a support ticket.
3. The machine learning model predicts the ticket category.
4. The resolution engine recommends a suitable solution.
5. The auto-approval system evaluates the ticket.
6. Eligible tickets are resolved automatically.
7. Other tickets are reviewed by an administrator.
8. Customers track resolutions and provide feedback.

## Project Structure

```text
customer_support_app/
|
|-- app.py
|-- category_predictor.py
|-- resolution_suggester.py
|-- auto_approval.py
|-- customer_auth.py
|-- security.py
|
|-- data/
|   |-- README.md
|
|-- templates/
|-- static/
|-- screenshots/
|
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md
```

Private runtime CSV files and unreviewed historical
training data are excluded from version control.

## Screenshots

### Overview Dashboard

![Overview Dashboard](./customer_support_app/screenshots/dashboard.png)

### Submit Ticket

![Submit Ticket](./customer_support_app/screenshots/submit-ticket.png)

### Customer Login

![Customer Login](./customer_support_app/screenshots/customer-login.png)

### Customer Dashboard

![Customer Dashboard](./customer_support_app/screenshots/customer-dashboard.png)

### Administrator Login

![Administrator Login](./customer_support_app/screenshots/admin-login.png)

### Administrator Dashboard

![Administrator Dashboard](./customer_support_app/screenshots/admin-dashboard.png)

### AI Approval Settings

![AI Settings](./customer_support_app/screenshots/ai-settings.png)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/shanmugesh02/ResolveAI.git
cd ResolveAI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a .env file using .env.example as a reference.

Generate a Flask secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Generate an administrator password hash:

```bash
python -c "from werkzeug.security import generate_password_hash; from getpass import getpass; print(generate_password_hash(getpass('Admin password: ')))"
```

Store the generated values in the local .env file.

Never commit the .env file to GitHub.

### 5. Prepare training data

The AI components require compatible historical ticket
training data.

Private training data is not included in this repository.
A reviewed or synthetic dataset matching the application's
expected schema must be provided before running the AI
components.

### 6. Run the application

```bash
python app.py
```

Open:

http://127.0.0.1:5000

## Project Highlights

- End-to-end full-stack application development
- Integration of machine learning with a web application
- Natural language processing for resolution recommendations
- Customer and administrator authentication
- Responsive dashboard design
- Secure configuration management
- AI-assisted support workflow automation

## Future Enhancements

- Database migration for improved concurrent access
- Email notifications
- Password recovery and email verification
- Advanced AI performance monitoring
- Automated security and integration testing
- Cloud deployment

## Developer

**Shanmugeshwaran S**

B.Tech Information Technology

University College of Engineering, BIT Campus,
Anna University, Tiruchirappalli

Interests: Full-Stack Development, Python,
Artificial Intelligence and Machine Learning.

## Project Status

Portfolio project under active development.

This application is intended for learning and demonstration.
CSV storage is retained for simplicity. Additional security,
data protection and concurrency improvements are required
for production use.
