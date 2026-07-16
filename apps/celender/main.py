import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

ROOT = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Celender")

@app.get("/{full_path:path}")
async def serve(full_path: str):
    if not full_path or full_path == "/":
        full_path = "index.html"
    file_path = os.path.normpath(os.path.join(ROOT, full_path))
    if not file_path.startswith(os.path.normpath(ROOT)):
        raise HTTPException(403)
    if not os.path.isfile(file_path):
        raise HTTPException(404)
    return FileResponse(file_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
