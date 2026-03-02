from datetime import timedelta


def format_seconds(seconds):
    """Convert seconds to hh:mm:ss format."""
    return str(timedelta(seconds=int(float(seconds))))


def format_usd(amount):
    """Format a dollar amount with 6 decimal places."""
    return f"${float(amount):,.6f}"
