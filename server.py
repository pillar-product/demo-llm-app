from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from api.middleware.auth import auth_middleware
from api.agents.medical.agent import router as medical_agent_router


app = FastAPI(title="Pillar Security Demo Application", description="Pillar Security Demo Application", version="1.0.0", root_path="/api")

# Add authentication middleware
app.middleware("http")(auth_middleware)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Include the agent router
app.include_router(medical_agent_router)

@app.get("/")
async def root():
    return {"message": "Pillar Security Demo Application"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8111) 