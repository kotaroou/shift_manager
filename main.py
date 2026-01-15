from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from routers import stores, shifts, reports

app = FastAPI(title="Shift Manager")

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

app.include_router(stores.router)
app.include_router(shifts.router)
app.include_router(reports.router)

@app.get("/")
def dashboard(request: Request):
    return RedirectResponse(url="/shifts") 