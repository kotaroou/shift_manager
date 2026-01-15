from fastapi import APIRouter, Depends, Request, Form, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import date, time, datetime
from typing import Optional
from database import get_db
from models import Shift, Store
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/shifts", tags=["shifts"])
templates = Jinja2Templates(directory="templates")

@router.get("/")
def list_shifts(
    request: Request, 
    store_id: Optional[int] = None, 
    start_date: Optional[date] = None, 
    end_date: Optional[date] = None, 
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Shift).join(Store)
    if store_id:
        query = query.filter(Shift.store_id == store_id)
    if start_date:
        query = query.filter(Shift.work_date >= start_date)
    if end_date:
        query = query.filter(Shift.work_date <= end_date)
    if keyword:
        query = query.filter((Store.name.contains(keyword)) | (Shift.memo.contains(keyword)))
    
    shifts = query.order_by(Shift.work_date.desc(), Shift.start_time).all()
    stores = db.query(Store).all()
    
    return templates.TemplateResponse("shifts/list.html", {
        "request": request, "shifts": shifts, "stores": stores,
        "search_params": {"store_id": store_id, "start_date": start_date, "end_date": end_date, "keyword": keyword}
    })

@router.get("/new")
def new_shift_form(request: Request, db: Session = Depends(get_db)):
    stores = db.query(Store).all()
    # Default values or empty
    return templates.TemplateResponse("shifts/form.html", {
        "request": request, 
        "stores": stores,
        "shift": None
    })

@router.post("/new")
def create_shift(
    request: Request, 
    store_id: int = Form(...),
    work_date: date = Form(...),
    start_time: str = Form(...),
    end_time: str = Form(...),
    break_minutes: int = Form(0),
    hourly_wage: int = Form(...),
    transport_yen: int = Form(0),
    memo: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        t_start = datetime.strptime(start_time, "%H:%M").time()
        t_end = datetime.strptime(end_time, "%H:%M").time()
        
        if t_start >= t_end:
            raise ValueError("終了時刻は開始時刻より後である必要があります。")

        new_shift = Shift(
            store_id=store_id, work_date=work_date, start_time=t_start, end_time=t_end,
            break_minutes=break_minutes, hourly_wage=hourly_wage, transport_yen=transport_yen, memo=memo
        )
        db.add(new_shift)
        db.commit()
        return RedirectResponse(url="/shifts", status_code=303)
        
    except ValueError as ve:
        error_msg = str(ve)
    except IntegrityError:
        db.rollback()
        error_msg = "このシフトは既に登録されています（重複）。"
    except Exception as e:
        error_msg = f"エラーが発生しました: {e}"

    # Return to form with error and data
    stores = db.query(Store).all()
    # Mock shift object to repopulate form is a bit tricky without a proper schema or dict access in template
    # Simulating a dict-like object or passing individual fields
    form_data = {
        "store_id": store_id, "work_date": work_date, "start_time": start_time, "end_time": end_time,
        "break_minutes": break_minutes, "hourly_wage": hourly_wage, "transport_yen": transport_yen, "memo": memo
    }
    return templates.TemplateResponse("shifts/form.html", {
        "request": request, "stores": stores, "error": error_msg, "form_data": form_data
    })

@router.get("/{shift_id}/edit")
def edit_shift_form(shift_id: int, request: Request, db: Session = Depends(get_db)):
    shift = db.query(Shift).filter(Shift.id == shift_id).first()
    if not shift:
        return RedirectResponse(url="/shifts")
    stores = db.query(Store).all()
    return templates.TemplateResponse("shifts/form.html", {"request": request, "stores": stores, "shift": shift})

@router.post("/{shift_id}/edit")
def update_shift(
    shift_id: int,
    request: Request, 
    store_id: int = Form(...),
    work_date: date = Form(...),
    start_time: str = Form(...),
    end_time: str = Form(...),
    break_minutes: int = Form(0),
    hourly_wage: int = Form(...),
    transport_yen: int = Form(0),
    memo: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    shift = db.query(Shift).filter(Shift.id == shift_id).first()
    if not shift:
        return RedirectResponse(url="/shifts")
        
    try:
        t_start = datetime.strptime(start_time, "%H:%M").time()
        t_end = datetime.strptime(end_time, "%H:%M").time()
        
        if t_start >= t_end:
            raise ValueError("終了時刻は開始時刻より後である必要があります。")

        shift.store_id = store_id
        shift.work_date = work_date
        shift.start_time = t_start
        shift.end_time = t_end
        shift.break_minutes = break_minutes
        shift.hourly_wage = hourly_wage
        shift.transport_yen = transport_yen
        shift.memo = memo
        
        db.commit()
        return RedirectResponse(url="/shifts", status_code=303)
        
    except Exception as e:
        if isinstance(e, IntegrityError):
            db.rollback()
            error_msg = "このシフトは既に登録されています（重複）。"
        else:
             error_msg = str(e)
        
        stores = db.query(Store).all()
        # Repopulate
        # Using the same shift object but modifying it (careful with session state, but here it's fine for simple case or use form_data)
        # Better to pass form_data to override
        form_data = {
            "store_id": store_id, "work_date": work_date, "start_time": start_time, "end_time": end_time,
            "break_minutes": break_minutes, "hourly_wage": hourly_wage, "transport_yen": transport_yen, "memo": memo,
            "id": shift_id
        }
        return templates.TemplateResponse("shifts/form.html", {
            "request": request, "stores": stores, "error": error_msg, "form_data": form_data, "shift": shift # shift might be partially updated in session? No, not flushed.
        })

@router.post("/{shift_id}/delete")
def delete_shift(shift_id: int, db: Session = Depends(get_db)):
    shift = db.query(Shift).filter(Shift.id == shift_id).first()
    if shift:
        db.delete(shift)
        db.commit()
    return RedirectResponse(url="/shifts", status_code=303)
