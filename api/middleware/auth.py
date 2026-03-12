import os
from fastapi import Request
from fastapi.responses import JSONResponse
import dotenv

# Get the password from environment variable
dotenv.load_dotenv()

DEMO_PASSWORD = os.getenv('DEMO_LLM_APP_PASSWORD')

if DEMO_PASSWORD is None:
    raise RuntimeError('DEMO_LLM_APP_PASSWORD environment variable is required')

async def auth_middleware(request: Request, call_next):
    """
    Authentication middleware that checks for DEMO_LLM_APP_PASSWORD in Authorization header
    """
    # Skip auth for health check and root endpoints
    if request.url.path in ["/", "/health",]:
        response = await call_next(request)
        return response
    
    # Check for Authorization header
    auth_header = request.headers.get("Authorization")
    
    if not auth_header:
        return JSONResponse(
            status_code=401,
            content={"detail": "Authorization header is required"}
        )
    
    # Check if it's Bearer token format
    if not auth_header.startswith("Bearer "):
        return JSONResponse(
            status_code=401,
            content={"detail": "Authorization header must be in 'Bearer <token>' format"}
        )
    
    # Extract the token
    token = auth_header.replace("Bearer ", "")
    
    # Validate the token
    if token != DEMO_PASSWORD:
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid authentication token"}
        )
    
    # If authentication passes, continue with the request
    response = await call_next(request)
    return response 