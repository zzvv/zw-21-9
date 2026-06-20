from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.models import Enrollment, EnrollmentStatusLog
from app.schemas.schemas import EnrollmentOut, EnrollmentCreate, EnrollmentStatusChange
from app.routers.auth import get_current_user, require_role

router = APIRouter()

VALID_STATUSES = ['enrolled', 'payed', 'partial_refund', 'transfer_pending', 'cancelled', 'completed']
LEGACY_STATUSES = ['active']

def log_status_change(db: Session, enrollment: Enrollment, new_status: str, operator, remark: str = None):
    log = EnrollmentStatusLog(
        enrollment_id=enrollment.id,
        previous_status=enrollment.status,
        new_status=new_status,
        operator_id=operator.id if operator else None,
        operator_name=operator.real_name if operator and operator.real_name else (operator.username if operator else None),
        remark=remark
    )
    db.add(log)
    enrollment.status = new_status

def ensure_initial_status_log(db: Session, enrollment: Enrollment):
    if not enrollment.status_logs:
        initial_log = EnrollmentStatusLog(
            enrollment_id=enrollment.id,
            previous_status=None,
            new_status=enrollment.status,
            operator_id=None,
            operator_name='系统初始化',
            remark='历史数据迁移，初始化状态记录'
        )
        db.add(initial_log)
        db.commit()
        db.refresh(enrollment)

@router.get("", response_model=List[EnrollmentOut])
def list_enrollments(student_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    q = db.query(Enrollment)
    if student_id: q = q.filter(Enrollment.student_id == student_id)
    if status: q = q.filter(Enrollment.status == status)
    return q.order_by(Enrollment.created_at.desc()).all()

@router.get("/{eid}", response_model=EnrollmentOut)
def get_enrollment(eid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = db.query(Enrollment).filter(Enrollment.id == eid).first()
    if not e: raise HTTPException(status_code=404, detail="报名不存在")
    ensure_initial_status_log(db, e)
    return e

@router.post("", response_model=EnrollmentOut)
def create_enrollment(data: EnrollmentCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = Enrollment(**data.dict())
    db.add(e)
    db.commit()
    db.refresh(e)
    log_status_change(db, e, 'enrolled', current_user, '学员报名')
    db.commit()
    db.refresh(e)
    return e

@router.post("/{eid}/consume")
def consume_lesson(eid: int, db: Session = Depends(get_db), current_user=Depends(require_role("admin", "manager", "teacher"))):
    e = db.query(Enrollment).filter(Enrollment.id == eid).first()
    if not e: raise HTTPException(status_code=404, detail="报名不存在")
    if e.used_lessons >= e.total_lessons:
        raise HTTPException(status_code=400, detail="课时已用完")
    e.used_lessons += 1
    if e.used_lessons >= e.total_lessons:
        log_status_change(db, e, 'completed', current_user, '课时用完，报名完成')
    db.commit()
    return {"message": "扣课成功", "used_lessons": e.used_lessons}

@router.post("/{eid}/cancel")
def cancel_enrollment(eid: int, db: Session = Depends(get_db), current_user=Depends(require_role("admin", "manager"))):
    e = db.query(Enrollment).filter(Enrollment.id == eid).first()
    if not e: raise HTTPException(status_code=404, detail="报名不存在")
    log_status_change(db, e, 'cancelled', current_user, '报名取消')
    db.commit()
    return {"message": "报名已取消"}

@router.post("/{eid}/status", response_model=EnrollmentOut)
def change_status(eid: int, data: EnrollmentStatusChange, db: Session = Depends(get_db), current_user=Depends(require_role("admin", "manager"))):
    e = db.query(Enrollment).filter(Enrollment.id == eid).first()
    if not e: raise HTTPException(status_code=404, detail="报名不存在")
    if data.new_status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"无效状态: {data.new_status}")
    if e.status == data.new_status:
        raise HTTPException(status_code=400, detail="状态未变化")
    ensure_initial_status_log(db, e)
    log_status_change(db, e, data.new_status, current_user, data.remark)
    db.commit()
    db.refresh(e)
    return e
