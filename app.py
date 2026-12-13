from flask import Flask, render_template, request, redirect, url_for, session
import csv
import uuid
from datetime import datetime, timedelta
from collections import Counter
from category_predictor import category_predictor
from resolution_suggester import get_suggested_resolution
from auto_approval import AutoApprovalSystem
from dotenv import load_dotenv
from werkzeug.security import check_password_hash
from flask import abort
from customer_auth import (
    register_customer,
    authenticate_customer,
    find_customer_by_id
)
from functools import wraps
import os


# Load private environment configuration

load_dotenv(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        ".env"
    )
)
# ================= APPLICATION ENVIRONMENT =================

APP_ENV = os.getenv(
    "APP_ENV",
    "development"
).strip().lower()

if APP_ENV not in ["development", "production"]:

    raise RuntimeError(
        "Invalid APP_ENV. "
        "Use development or production."
    )

IS_PRODUCTION = APP_ENV == "production"

# Keep the environment consistent across modules

os.environ["APP_ENV"] = APP_ENV
from security import init_security, limiter

app = Flask(__name__)

# Read secure configuration

app.secret_key = os.getenv("SECRET_KEY")

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")

# Verify configuration

if not all([
    app.secret_key,
    ADMIN_USERNAME,
    ADMIN_PASSWORD_HASH
]):
    raise RuntimeError(
        "Missing security configuration in .env file"
    )

# Session security settings

app.config.update(

    SESSION_COOKIE_HTTPONLY=True,

    SESSION_COOKIE_SAMESITE="Lax",

    SESSION_COOKIE_SECURE=IS_PRODUCTION,

    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30)

)
# Initialize application security

init_security(app)


auto_approver = AutoApprovalSystem()
predictor = category_predictor()
predictor.train()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TICKETS_CSV = os.path.join(BASE_DIR, "data", "tickets.csv")
HISTORICAL_CSV = os.path.join(BASE_DIR, "data", "historical_tickets.csv")

CSV_HEADERS = [
    'ticket_id', 'customer_id', 'date_created', 'category', 
    'subcategory', 'priority', 'issue_description', 'resolution', 
    'resolution_time_hours', 'customer_satisfaction', 'agent_id'
]

def init_csv():
    if not os.path.exists(TICKETS_CSV):
        with open(TICKETS_CSV, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)

init_csv()

# ================= CUSTOMER AUTHENTICATION =================

def customer_login_required(view_function):

    @wraps(view_function)

    def protected_view(*args, **kwargs):

        customer_id = session.get("customer_id")

        if not session.get("customer_logged_in"):

            return redirect(
                url_for("customer_login")
            )

        if not customer_id:

            session.clear()

            return redirect(
                url_for("customer_login")
            )

        customer = find_customer_by_id(
            customer_id
        )

        if customer is None:

            session.clear()

            return redirect(
                url_for("customer_login")
            )

        return view_function(*args, **kwargs)

    return protected_view




@app.route('/')
def index():

    # Read ticket data
    with open(TICKETS_CSV, 'r', encoding='utf-8', newline='') as f:
        tickets = list(csv.DictReader(f))

    # ================= STATISTICS =================

    total_tickets = len(tickets)

    resolved_tickets = sum(
        1 for ticket in tickets
        if ticket['resolution'].strip()
    )

    pending_tickets = total_tickets - resolved_tickets

    ai_approved = sum(
        1 for ticket in tickets
        if ticket['agent_id'] == 'AUTO'
        and ticket['resolution'].strip()
    )

    resolution_rate = round(
        resolved_tickets / total_tickets * 100
    ) if total_tickets > 0 else 0

    ai_automation_rate = round(
        ai_approved / total_tickets * 100
    ) if total_tickets > 0 else 0

    # ================= CATEGORY DISTRIBUTION =================

    category_counts = Counter(
        ticket['category'].strip() or 'Uncategorized'
        for ticket in tickets
    )

    colors = [
        '#6854ed',
        '#2588ef',
        '#19c66b',
        '#f5a623',
        '#ec4899',
        '#06b6d4'
    ]

    max_count = max(category_counts.values(), default=1)

    categories = []

    for i, (category, count) in enumerate(
        category_counts.most_common()
    ):

        categories.append({
            'name': category,
            'count': count,
            'percentage': round(count / max_count * 100),
            'color': colors[i % len(colors)]
        })

    # ================= TICKET VOLUME CHART =================

    today = datetime.now().date()

    last_seven_days = [
        today - timedelta(days=i)
        for i in range(6, -1, -1)
    ]

    chart_labels = []
    incoming_data = []
    resolved_data = []

    for day in last_seven_days:

        chart_labels.append(day.strftime('%a'))

        date_string = day.strftime('%Y-%m-%d')

        daily_tickets = [
            ticket for ticket in tickets
            if ticket['date_created'].startswith(date_string)
        ]

        incoming_data.append(len(daily_tickets))

        resolved_data.append(
            sum(
                1 for ticket in daily_tickets
                if ticket['resolution'].strip()
            )
        )

    # ================= RECENT TICKETS =================

    recent_tickets = []

    if session.get('admin_logged_in'):

        sorted_tickets = sorted(
            tickets,
            key=lambda ticket: ticket['date_created'],
            reverse=True
        )

        for ticket in sorted_tickets[:5]:

            if ticket['resolution'].strip():

                if ticket['agent_id'] == 'AUTO':
                    status = 'AI Approved'
                    status_class = 'approved'

                else:
                    status = 'Resolved'
                    status_class = 'resolved'

            else:
                status = 'Pending'
                status_class = 'pending'

            recent_tickets.append({
                'ticket_id': ticket['ticket_id'][:8].upper(),
                'category': ticket['category'],
                'priority': ticket['priority'],
                'status': status,
                'status_class': status_class
            })

    # ================= RENDER DASHBOARD =================

    return render_template(
        'index.html',
        total_tickets=total_tickets,
        resolved_tickets=resolved_tickets,
        pending_tickets=pending_tickets,
        ai_approved=ai_approved,
        ai_automation_rate=ai_automation_rate,
        resolution_rate=resolution_rate,
        categories=categories,
        chart_labels=chart_labels,
        incoming_data=incoming_data,
        resolved_data=resolved_data,
        recent_tickets=recent_tickets
    )



    # Latest 5 tickets
    recent_tickets = []

    sorted_tickets = sorted(
        tickets,
        key=lambda ticket: ticket['date_created'],
        reverse=True
    )

    for ticket in sorted_tickets[:5]:

        if ticket['resolution'].strip():

            if ticket['agent_id'] == 'AUTO':
                status = 'AI Approved'
                status_class = 'approved'
            else:
                status = 'Resolved'
                status_class = 'resolved'

        else:
            status = 'Pending'
            status_class = 'pending'

        recent_tickets.append({
            'ticket_id': ticket['ticket_id'][:8].upper(),
            'category': ticket['category'],
            'priority': ticket['priority'],
            'status': status,
            'status_class': status_class
        })




@app.route('/submit_ticket', methods=['GET', 'POST'])
@customer_login_required
@limiter.limit("10 per minute; 50 per hour", methods=["POST"])
def submit_ticket():
    if request.method == 'POST':
                # Validate ticket input

        priority = request.form.get(
            'priority', ''
        ).strip().title()

        issue_description = request.form.get(
            'issue_description', ''
        ).strip()

        if priority not in [
            'Low',
            'Medium',
            'High'
        ]:

            abort(400)

        if not 10 <= len(issue_description) <= 2000:

            abort(400)
        ticket_data = {
            'ticket_id': str(uuid.uuid4()),
            'customer_id': session['customer_id'],
            'date_created': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'priority': priority,
            'issue_description': issue_description,
            'resolution': '',
            'resolution_time_hours': '',
            'customer_satisfaction': '',
            'agent_id': ''
        }
        
        category, subcategory = predictor.predict_category(ticket_data['issue_description'])
        suggested_resolution = get_suggested_resolution(ticket_data['issue_description'])
        
        approval_result = auto_approver.evaluate_response(
            new_issue=ticket_data['issue_description'],
            draft_resolution=suggested_resolution,
            category=category
        )
        
        if approval_result['auto_approved']:
            ticket_data.update({
                'resolution': suggested_resolution,
                'resolution_time_hours': 0,
                'agent_id': 'AUTO'
            })
        

        with open(TICKETS_CSV, 'a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                ticket_data['ticket_id'],
                ticket_data['customer_id'],
                ticket_data['date_created'],
                category,
                subcategory,
                ticket_data['priority'],
                ticket_data['issue_description'],
                ticket_data['resolution'],
                ticket_data['resolution_time_hours'],
                ticket_data['customer_satisfaction'],
                ticket_data['agent_id']
            ])
            
        return redirect(url_for('customer_dashboard'))
    
    return render_template('submit_ticket.html')

# ================= CUSTOMER REGISTRATION =================

@app.route(
    '/customer/register',
    methods=['GET', 'POST']
)
@limiter.limit("5 per hour", methods=["POST"])

def customer_register():

    if session.get('customer_logged_in'):

        return redirect(
            url_for('customer_dashboard')
        )

    error = None

    if request.method == 'POST':

        full_name = request.form.get(
            'full_name', ''
        )

        email = request.form.get(
            'email', ''
        )

        password = request.form.get(
            'password', ''
        )

        confirm_password = request.form.get(
            'confirm_password', ''
        )

        success, message = register_customer(
            full_name,
            email,
            password,
            confirm_password
        )

        if success:

            session['registration_success'] = True

            return redirect(
                url_for('customer_login')
            )

        error = message

    return render_template(
        'customer_register.html',
        error=error
    )


# ================= CUSTOMER LOGIN =================

@app.route(
    '/customer/login',
    methods=['GET', 'POST']
)
@limiter.limit("5 per minute; 30 per hour", methods=["POST"])
def customer_login():

    if session.get('customer_logged_in'):

        return redirect(
            url_for('customer_dashboard')
        )

    error = None

    success = session.pop(
        'registration_success',
        False
    )

    if request.method == 'POST':

        email = request.form.get(
            'email', ''
        ).strip()

        password = request.form.get(
            'password', ''
        )

        customer = authenticate_customer(
            email,
            password
        )

        if customer:

            # Clear previous session

            session.clear()

            # Create customer session

            session['customer_logged_in'] = True

            session['customer_id'] = (
                customer['customer_id']
            )

            session['customer_name'] = (
                customer['full_name']
            )

            session.permanent = True

            return redirect(
                url_for('customer_dashboard')
            )

        error = "Invalid email or password."

    return render_template(
        'customer_login.html',
        error=error,
        success=success
    )


# ================= CUSTOMER LOGOUT =================

@app.route(
    '/customer/logout',
    methods=['POST']
)
def customer_logout():

    session.clear()

    return redirect(
        url_for('customer_login')
    )



@app.route('/admin/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute; 30 per hour", methods=["POST"])
def admin_login():

    # Redirect already authenticated administrators

    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':

        username = request.form.get(
            'username', ''
        ).strip()

        password = request.form.get(
            'password', ''
        )

        # Verify password against stored hash

        password_valid = check_password_hash(
            ADMIN_PASSWORD_HASH,
            password
        )

        if (
            username == ADMIN_USERNAME
            and password_valid
        ):

            # Clear previous session data

            session.clear()

            # Create authenticated session

            session['admin_logged_in'] = True

            session['admin_id'] = '001'

            session['admin_username'] = username

            session.permanent = True

            return redirect(
                url_for('admin_dashboard')
            )

        return render_template(
            'admin_login.html',
            error='Invalid username or password'
        )

    return render_template('admin_login.html')



@app.route('/admin/dashboard')
def admin_dashboard():

    # Check administrator login
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    # Read all tickets
    with open(TICKETS_CSV, 'r',
              encoding='utf-8', newline='') as f:

        all_tickets = list(csv.DictReader(f))

    # Calculate ticket statistics
    total_tickets = len(all_tickets)

    resolved_tickets = sum(
        1 for ticket in all_tickets
        if ticket['resolution'].strip()
    )

    pending_tickets = total_tickets - resolved_tickets

    ai_approved = sum(
        1 for ticket in all_tickets
        if ticket['agent_id'] == 'AUTO'
        and ticket['resolution'].strip()
    )

    manual_resolved = resolved_tickets - ai_approved

    # Calculate resolution rate
    resolution_rate = (
        round(resolved_tickets / total_tickets * 100)
        if total_tickets > 0 else 0
    )

    # Calculate automation rate
    automation_rate = (
        round(ai_approved / total_tickets * 100)
        if total_tickets > 0 else 0
    )

    # Calculate customer satisfaction
    ratings = []

    for ticket in all_tickets:

        rating = ticket.get(
            'customer_satisfaction', ''
        ).strip()

        try:
            rating_value = float(rating)

            if 1 <= rating_value <= 5:
                ratings.append(rating_value)

        except (ValueError, TypeError):
            pass

    average_satisfaction = (
        round(sum(ratings) / len(ratings), 1)
        if ratings else None
    )

    # Get pending tickets
    tickets = [
        ticket for ticket in all_tickets
        if not ticket['resolution'].strip()
    ]

    # Display high-priority tickets first
    priority_order = {
        'high': 0,
        'medium': 1,
        'low': 2
    }

    tickets.sort(
        key=lambda ticket: ticket['date_created'],
        reverse=True
    )

    tickets.sort(
        key=lambda ticket: priority_order.get(
            ticket['priority'].lower(), 3
        )
    )

    # Generate suggested resolutions
    for ticket in tickets:

        ticket['suggested_resolution'] = (
            get_suggested_resolution(
                ticket['issue_description']
            )
        )

    # Get available pending ticket categories
    categories = sorted({
        ticket['category']
        for ticket in tickets
        if ticket['category']
    })

    # Send data to HTML
    return render_template(
        'admin_dashboard.html',

        tickets=tickets,

        total_tickets=total_tickets,

        pending_tickets=pending_tickets,

        resolved_tickets=resolved_tickets,

        ai_approved=ai_approved,

        manual_resolved=manual_resolved,

        resolution_rate=resolution_rate,

        automation_rate=automation_rate,

        average_satisfaction=average_satisfaction,

        rating_count=len(ratings),

        categories=categories
    )
@app.route('/admin/logout', methods=['POST'])
def admin_logout():

    session.clear()

    return redirect(url_for('admin_login'))


@app.route(
    '/resolve/<ticket_id>',
    methods=['POST']
)
def resolve_ticket(ticket_id):

    # Verify administrator authentication

    if not session.get('admin_logged_in'):

        return redirect(
            url_for('admin_login')
        )

    # Read and validate resolution

    resolution = request.form.get(
        'resolution', ''
    ).strip()

    resolution_time = request.form.get(
        'resolution_time', ''
    ).strip()

    if not 1 <= len(resolution) <= 5000:

        abort(400)

    # Validate resolution time

    try:

        resolution_hours = float(
            resolution_time
        )

    except (ValueError, TypeError):

        abort(400)

    if not 0 <= resolution_hours <= 8760:

        abort(400)

    # Read ticket records

    with open(
        TICKETS_CSV,
        'r',
        encoding='utf-8',
        newline=''
    ) as file:

        rows = list(
            csv.DictReader(file)
        )

    updated = False

    # Find the requested ticket

    for row in rows:

        if row['ticket_id'] == ticket_id:

            # Prevent duplicate resolution

            if (row.get('resolution') or '').strip():

                abort(400)

            row['resolution'] = resolution

            row['resolution_time_hours'] = str(
                resolution_hours
            )

            row['agent_id'] = (
                'ADMIN_' +
                session.get('admin_id', '001')
            )

            updated = True

            break

    # Reject unknown ticket IDs

    if not updated:

        abort(404)

    # Save updated ticket records

    with open(
        TICKETS_CSV,
        'w',
        encoding='utf-8',
        newline=''
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=CSV_HEADERS
        )

        writer.writeheader()

        writer.writerows(rows)

    return redirect(
        url_for('admin_dashboard')
    )



@app.route(
    '/customer/dashboard',
    methods=['GET', 'POST']
)
@customer_login_required
def customer_dashboard():

    customer_id = session['customer_id']

    # Read all tickets

    with open(
        TICKETS_CSV,
        'r',
        encoding='utf-8',
        newline=''
    ) as file:

        all_tickets = list(
            csv.DictReader(file)
        )

    # Update customer satisfaction

    if request.method == 'POST':

        ticket_id = request.form.get(
            'ticket_id', ''
        )

        satisfaction = request.form.get(
            'satisfaction', ''
        )

        # Validate rating

        if satisfaction not in [
            '1', '2', '3', '4', '5'
        ]:

            abort(400)

        updated = False

        for ticket in all_tickets:

            # Verify ticket ownership

            if (
                ticket['ticket_id'] == ticket_id
                and ticket['customer_id'] == customer_id
                and (ticket.get('resolution') or '').strip()
            ):

                ticket['customer_satisfaction'] = (
                    satisfaction
                )

                updated = True

                break

        # Reject unauthorized updates

        if not updated:

            abort(404)

        # Save updated ticket records

        with open(
            TICKETS_CSV,
            'w',
            encoding='utf-8',
            newline=''
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=CSV_HEADERS
            )

            writer.writeheader()

            writer.writerows(all_tickets)

        return redirect(
            url_for('customer_dashboard')
        )

    # Show only authenticated customer's tickets

    tickets = [

        ticket for ticket in all_tickets

        if ticket['customer_id'] == customer_id

    ]

    # Generate suggested resolutions

    for ticket in tickets:

        if not (ticket.get('resolution') or '').strip():

            ticket['suggested_resolution'] = (
                get_suggested_resolution(
                    ticket['issue_description']
                )
            )

        else:

            ticket['suggested_resolution'] = (
                ticket['resolution']
            )

    # Display latest tickets first

    tickets.sort(
        key=lambda ticket: ticket['date_created'],
        reverse=True
    )

    return render_template(

        'customer_dashboard.html',

        tickets=tickets,

        customer_name=session.get(
            'customer_name', 'Customer'
        ),

        customer_id=customer_id

    )



@app.route('/admin/thresholds', methods=['GET', 'POST'])
def manage_thresholds():

    # Administrator authentication
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    error = None

    # Update AI thresholds
    if request.method == 'POST':

        new_thresholds = {}

        # Validate all submitted values first
        for category in auto_approver.category_thresholds:

            value = request.form.get(
                f'threshold_{category}'
            )

            try:

                threshold = float(value)

                if not 0 <= threshold <= 1:
                    raise ValueError

                new_thresholds[category] = threshold

            except (ValueError, TypeError):

                error = (
                    f'Invalid threshold for {category}. '
                    'Please select a valid percentage.'
                )

                break

        # Save only when all values are valid
        if error is None:

            for category, threshold in new_thresholds.items():

                auto_approver.update_threshold(
                    category,
                    threshold
                )

            session['thresholds_saved'] = True

            return redirect(
                url_for('manage_thresholds')
            )

    # Success message
    success = session.pop(
        'thresholds_saved', False
    )

    # Read ticket records
    with open(TICKETS_CSV, 'r',
              encoding='utf-8', newline='') as f:

        all_tickets = list(csv.DictReader(f))

    # Calculate statistics
    total_tickets = len(all_tickets)

    resolved_tickets = sum(
        1 for ticket in all_tickets
        if (ticket.get('resolution') or '').strip()
    )

    ai_approved = sum(
        1 for ticket in all_tickets
        if ticket.get('agent_id') == 'AUTO'
        and (ticket.get('resolution') or '').strip()
    )

    pending_tickets = (
        total_tickets - resolved_tickets
    )

    automation_rate = (
        round(ai_approved / total_tickets * 100)
        if total_tickets else 0
    )

    # Current confidence thresholds
    thresholds = dict(
        auto_approver.category_thresholds
    )

    average_threshold = (
        round(
            sum(thresholds.values())
            / len(thresholds) * 100
        )
        if thresholds else 0
    )

    # Render AI Settings page
    return render_template(
        'admin_thresholds.html',

        thresholds=thresholds,

        stats=auto_approver.get_approval_stats(),

        total_tickets=total_tickets,

        ai_approved=ai_approved,

        pending_tickets=pending_tickets,

        automation_rate=automation_rate,

        average_threshold=average_threshold,

        success=success,

        error=error
    )

# ================= START APPLICATION =================

if __name__ == '__main__':

    if IS_PRODUCTION:

        raise RuntimeError(
            "Use a production WSGI server "
            "to run ResolveAI in production."
        )

    print("=" * 50)

    print("ResolveAI - Intelligent Support Platform")

    print(f"Environment: {APP_ENV}")

    print("Debug Mode: Enabled")

    print("Server: http://127.0.0.1:5000")

    print("=" * 50)

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=True

    )

