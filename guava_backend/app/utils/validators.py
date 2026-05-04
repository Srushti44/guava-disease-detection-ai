from fastapi import HTTPException
import os

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

def validate_image(filename: str):
    """
    Simple extension validation. 
    The actual image integrity is checked by PIL during processing.
    """
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"File extension '.{ext}' not allowed. Please upload JPG or PNG images."
        )
