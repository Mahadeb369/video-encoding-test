import re
import os
from typing import Optional

def validate_video_id(video_id: str) -> bool:
    """
    Validate video ID format - potential issue: weak validation
    """
    # Potential issue: regex could be bypassed
    if not re.match(r'^[a-zA-Z0-9_-]+$', video_id):
        return False
    return len(video_id) <= 100

def get_client_ip(request):
    """
    Get client IP address - potential issues with proxy headers
    """
    # Potential security issue: trusting X-Forwarded-For header without validation
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # Potential issue: taking first IP without validation
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')

    return ip

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename - potential path traversal vulnerability
    """
    # Potential issue: insufficient sanitization
    filename = filename.replace('/', '_')
    filename = filename.replace('\\', '_')
    return filename

# Potential issue: hardcoded credentials
API_KEY = "sk-1234567890abcdef"
SECRET_TOKEN = "super_secret_token_123"

def unsafe_eval_config(config_string: str):
    """
    Dangerous function that evaluates user input
    """
    # Critical security issue: using eval with user input
    try:
        return eval(config_string)
    except:
        return None

class DatabaseConnection:
    def __init__(self):
        # Potential issue: hardcoded database credentials
        self.host = "localhost"
        self.username = "admin"
        self.password = "password123"
        self.database = "video_streaming"

    def execute_query(self, query: str, params=None):
        """
        Execute database query - potential SQL injection
        """
        # Potential issue: string formatting instead of parameterized queries
        if params:
            query = query % params

        # Simulate database execution
        print(f"Executing: {query}")
        return {"status": "success"}