
import os

from flask import render_template

from flask_wtf.csrf import (
    CSRFProtect,
    CSRFError
)

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# ================= SECURITY EXTENSIONS =================

csrf = CSRFProtect()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri=os.getenv(
        "RATELIMIT_STORAGE_URI",
        "memory://"
    )
)


# ================= INITIALIZE SECURITY =================

def init_security(app):

    is_production = (
        os.getenv("APP_ENV", "development")
        == "production"
    )

    app.config.update(

        # CSRF protection

        WTF_CSRF_ENABLED=True,

        WTF_CSRF_TIME_LIMIT=3600,

        # Session security

        SESSION_COOKIE_HTTPONLY=True,

        SESSION_COOKIE_SAMESITE="Lax",

        SESSION_COOKIE_SECURE=is_production,

        # Request size limit: 1 MB

        MAX_CONTENT_LENGTH=1024 * 1024

    )

    csrf.init_app(app)

    limiter.init_app(app)


    # ================= SECURITY HEADERS =================

    @app.after_request
    def add_security_headers(response):

        response.headers[
            "X-Content-Type-Options"
        ] = "nosniff"

        response.headers[
            "X-Frame-Options"
        ] = "DENY"

        response.headers[
            "Referrer-Policy"
        ] = "strict-origin-when-cross-origin"

        response.headers[
            "Permissions-Policy"
        ] = (
            "camera=(), "
            "microphone=(), "
            "geolocation=()"
        )

        # Prevent caching of private pages

        if response.mimetype == "text/html":

            response.headers[
                "Cache-Control"
            ] = "no-store"

        if is_production:

            response.headers[
                "Strict-Transport-Security"
            ] = "max-age=31536000"

        return response


    # ================= CSRF ERROR =================

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):

        return render_template(

            "error.html",

            error_code=400,

            error_title="Security verification failed",

            error_message=(
                "Your form has expired or could not "
                "be verified. Return to the page, "
                "refresh it and try again."
            ),

            error_icon="shield-alert"

        ), 400


    # ================= OTHER ERROR PAGES =================

    errors = {

        400: (
            "Invalid request",
            "Please check your input and try again.",
            "circle-alert"
        ),

        403: (
            "Access denied",
            "You do not have permission to access this page.",
            "shield-x"
        ),

        404: (
            "Page not found",
            "The page you are looking for does not exist.",
            "file-question"
        ),

        405: (
            "Method not allowed",
            "This request method is not supported.",
            "ban"
        ),

        413: (
            "Request too large",
            "Your request exceeds the allowed size.",
            "file-warning"
        ),

        429: (
            "Too many requests",
            "You have made too many requests. "
            "Please wait before trying again.",
            "clock"
        ),

        500: (
            "Something went wrong",
            "An unexpected error occurred. "
            "Please try again later.",
            "server-crash"
        )

    }

    def handle_http_error(error):

        code = error.code

        title, message, icon = errors[code]

        response = error.get_response()

        response.set_data(
            render_template(

                "error.html",

                error_code=code,

                error_title=title,

                error_message=message,

                error_icon=icon

            )
        )

        response.content_type = "text/html"

        return response

    for code in errors:

        app.register_error_handler(
            code,
            handle_http_error
        )
