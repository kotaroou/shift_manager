from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from typing import Optional
from database import get_db
from models import Shift, Store
import calendar
from math import floor

router = APIRouter(prefix="/reports", tags=["reports"])
templates = Jinja2Templates(directory="templates")

@router.get("/monthly")
def monthly_report(request: Request, month: Optional[str] = None, db: Session = Depends(get_db)):
    # Default to current month
    today = date.today()
    if not month:
        month = today.strftime("%Y-%m")
    
    try:
        y, m = map(int, month.split('-'))
        start_date = date(y, m, 1)
        last_day = calendar.monthrange(y, m)[1]
        end_date = date(y, m, last_day)
    except ValueError:
        # Fallback
        y, m = today.year, today.month
        month = f"{y}-{m:02d}"
        start_date = date(y, m, 1)
        last_day = calendar.monthrange(y, m)[1]
        end_date = date(y, m, last_day)

    # Fetch shifts generic range filter (works for both SQLite and Postgres)
    shifts = db.query(Shift).filter(
        Shift.work_date >= start_date,
        Shift.work_date <= end_date
    ).order_by(Shift.work_date).all()

    # Calculate aggregates
    total_hours = 0.0
    total_base_pay = 0
    total_transport = 0

    daily_reports = []

    for shift in shifts:
        # Note: In SQLite, time objects might be returned, but let's be safe.
        # Shift.start_time is datetime.time
        
        t_start = datetime.combine(shift.work_date, shift.start_time)
        t_end = datetime.combine(shift.work_date, shift.end_time)
        
        diff_seconds = (t_end - t_start).total_seconds()
        work_minutes = int(diff_seconds // 60) - shift.break_minutes
        if work_minutes < 0: work_minutes = 0
        
        hours = work_minutes / 60
        
        base_pay = floor(work_minutes * shift.hourly_wage / 60)
        
        total_hours += hours
        total_base_pay += base_pay
        total_transport += shift.transport_yen
        
        daily_reports.append({
            "date": shift.work_date,
            "store": shift.store,
            "hours": round(hours, 2),
            "base_pay": base_pay,
            "transport": shift.transport_yen,
            "total": base_pay + shift.transport_yen
        })

    total_pay = total_base_pay + total_transport

    prev_m = m - 1 if m > 1 else 12
    prev_y = y if m > 1 else y - 1
    next_m = m + 1 if m < 12 else 1
    next_y = y if m < 12 else y + 1
    
    prev_month_str = f"{prev_y}-{prev_m:02d}"
    next_month_str = f"{next_y}-{next_m:02d}"

    return templates.TemplateResponse("reports/monthly.html", {
        "request": request, 
        "current_month": month,
        "daily_reports": daily_reports,
        "total_hours": round(total_hours, 2),
        "total_base_pay": total_base_pay,
        "total_transport": total_transport,
        "total_pay": total_pay,
        "prev_month": prev_month_str,
        "next_month": next_month_str
    })
