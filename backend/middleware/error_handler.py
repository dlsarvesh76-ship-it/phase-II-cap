"""
Centralized Error Handling Middleware.
Captures HTTP exceptions, validation errors, and uncaught exceptions across all Blueprints,
returning standardized, secure JSON error envelopes without leaking sensitive server internals.
"""
from flask import Flask, current_app
from werkzeug.exceptions import HTTPException
from utils.response import api_response
from utils.logger import logger

class APIError(Exception):
    """Base class for domain API errors."""
    def __init__(self, message: str = "An API error occurred.", status_code: int = 400, error_code: str = "BAD_REQUEST"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code

class ValidationError(APIError):
    """Raised when client request payload fails validation."""
    def __init__(self, message: str = "Invalid request parameters.", errors: dict | None = None):
        super().__init__(message=message, status_code=422, error_code="VALIDATION_ERROR")
        self.errors = errors or {}

class ResourceNotFoundError(APIError):
    """Raised when a requested resource does not exist."""
    def __init__(self, message: str = "Resource not found."):
        super().__init__(message=message, status_code=404, error_code="NOT_FOUND")

class AuthenticationError(APIError):
    """Raised when credentials or tokens are invalid or missing."""
    def __init__(self, message: str = "Authentication required."):
        super().__init__(message=message, status_code=401, error_code="UNAUTHORIZED")

class AuthorizationError(APIError):
    """Raised when authenticated user lacks permissions for an operation."""
    def __init__(self, message: str = "Access forbidden. Insufficient permissions."):
        super().__init__(message=message, status_code=403, error_code="FORBIDDEN")

class ConflictError(APIError):
    """Raised when a duplicate record or constraint conflict occurs."""
    def __init__(self, message: str = "Resource conflict detected."):
        super().__init__(message=message, status_code=409, error_code="CONFLICT")


def register_error_handlers(app: Flask):
    """Register uniform JSON error handlers on the Flask application."""

    @app.errorhandler(APIError)
    def handle_custom_api_error(err: APIError):
        logger.warning(f"APIError [{err.status_code}] ({err.error_code}): {err.message}")
        return api_response(
            success=False,
            message=err.message,
            error=err.error_code,
            status_code=err.status_code
        )

    @app.errorhandler(400)
    def bad_request(error):
        msg = getattr(error, 'description', 'Bad request.')
        return api_response(success=False, message=str(msg), error="BAD_REQUEST", status_code=400)

    @app.errorhandler(401)
    def unauthorized(error):
        msg = getattr(error, 'description', 'Authentication required. Please log in.')
        return api_response(success=False, message=str(msg), error="UNAUTHORIZED", status_code=401)

    @app.errorhandler(403)
    def forbidden(error):
        msg = getattr(error, 'description', 'Access forbidden. You do not have permission.')
        return api_response(success=False, message=str(msg), error="FORBIDDEN", status_code=403)

    @app.errorhandler(404)
    def not_found(error):
        msg = getattr(error, 'description', 'Endpoint or resource not found.')
        return api_response(success=False, message=str(msg), error="NOT_FOUND", status_code=404)

    @app.errorhandler(405)
    def method_not_allowed(error):
        return api_response(success=False, message="HTTP method not allowed on this endpoint.", error="METHOD_NOT_ALLOWED", status_code=405)

    @app.errorhandler(409)
    def conflict(error):
        msg = getattr(error, 'description', 'Resource conflict or duplicate entry.')
        return api_response(success=False, message=str(msg), error="CONFLICT", status_code=409)

    @app.errorhandler(422)
    def unprocessable_entity(error):
        msg = getattr(error, 'description', 'Unprocessable request payload.')
        return api_response(success=False, message=str(msg), error="VALIDATION_ERROR", status_code=422)

    @app.errorhandler(500)
    def internal_server_error(error):
        logger.error(f"InternalServerError: {error}", exc_info=True)
        # Avoid leaking internal stack trace or database connection strings in responses
        return api_response(
            success=False,
            message="Internal server error. Please try again later.",
            error="INTERNAL_SERVER_ERROR",
            status_code=500
        )

    @app.errorhandler(Exception)
    def unhandled_exception(error):
        # Allow standard HTTPExceptions to bubble to their specific status code handler
        if isinstance(error, HTTPException):
            return api_response(
                success=False,
                message=error.description,
                error=error.name.upper().replace(' ', '_'),
                status_code=error.code
            )
        logger.error(f"UnhandledException: {error}", exc_info=True)
        return api_response(
            success=False,
            message="An unexpected system error occurred. Please try again later.",
            error="INTERNAL_SERVER_ERROR",
            status_code=500
        )
