from datetime import datetime

def log(message):
    """Simple logger with timestamp"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}")
