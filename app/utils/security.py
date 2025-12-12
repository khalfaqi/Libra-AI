import re
from fastapi import HTTPException

def sanitize_input(text: str) -> str:
    # Clean malicious input
    if re.search(r'<script|javascript:|vbscript:|onload|onerror', text, re.IGNORECASE):
        raise HTTPException(status_code=400, detail="Invalid input detected")
    return text.strip()