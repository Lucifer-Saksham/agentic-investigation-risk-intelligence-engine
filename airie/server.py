from fastapi.staticfiles import StaticFiles
from airie.workspace import app
app.mount('/',StaticFiles(directory='frontend/dist',html=True))
