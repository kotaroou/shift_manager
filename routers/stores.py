from fastapi import APIRouter, Depends, Request, Form, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional
from database import get_db
from models import Store
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/stores", tags=["stores"])
templates = Jinja2Templates(directory="templates")

@router.get("/")
def list_stores(request: Request, db: Session = Depends(get_db)):
    stores = db.query(Store).all()
    return templates.TemplateResponse("stores/list.html", {"request": request, "stores": stores})

@router.get("/new")
def new_store_form(request: Request):
    return templates.TemplateResponse("stores/form.html", {"request": request})

@router.post("/new")
def create_store(request: Request, name: str = Form(...), db: Session = Depends(get_db)):
    try:
        new_store = Store(name=name)
        db.add(new_store)
        db.commit()
        return RedirectResponse(url="/stores", status_code=303)
    except IntegrityError:
        db.rollback()
        return templates.TemplateResponse("stores/form.html", {"request": request, "error": "その店舗名は既に登録されています。", "name": name})

@router.post("/{store_id}/delete")
def delete_store(store_id: int, db: Session = Depends(get_db)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if store:
        db.delete(store)
        db.commit()
    return RedirectResponse(url="/stores", status_code=303)
