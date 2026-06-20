from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.core.database import get_db
from app.models.models import Student, Enrollment, EnrollmentStatusLog
from app.schemas.schemas import StudentOut, StudentCreate, StudentDetailOut
from app.routers.auth import get_current_user, require_role

router = APIRouter()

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

@router.get("", response_model=List[StudentOut])
def list_students(q: Optional[str] = None, level: Optional[str] = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    query = db.query(Student)
    if q:
        query = query.filter((Student.name.contains(q)) | (Student.phone.contains(q)))
    if level:
        query = query.filter(Student.level == level)
    return query.order_by(Student.created_at.desc()).all()

@router.get("/{sid}", response_model=StudentDetailOut)
def get_student_detail(sid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    s = db.query(Student).filter(Student.id == sid).first()
    if not s: raise HTTPException(status_code=404, detail="学员不存在")
    
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == sid)\
        .options(joinedload(Enrollment.course), joinedload(Enrollment.schedule))\
        .order_by(Enrollment.created_at.desc()).all()
    
    for e in enrollments:
        ensure_initial_status_log(db, e)
    
    recent_status = db.query(EnrollmentStatusLog)\
        .join(Enrollment, EnrollmentStatusLog.enrollment_id == Enrollment.id)\
        .filter(Enrollment.student_id == sid)\
        .order_by(EnrollmentStatusLog.created_at.desc()).first()
    
    result = StudentDetailOut.from_orm(s)
    result.enrollments = enrollments
    result.recent_status = recent_status
    return result

@router.post("", response_model=StudentOut)
def create_student(data: StudentCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    s = Student(**data.dict()); db.add(s); db.commit(); db.refresh(s); return s

@router.put("/{sid}", response_model=StudentOut)
def update_student(sid: int, data: StudentCreate, db: Session = Depends(get_db), _=require_role("admin", "manager", "teacher")):
    s = db.query(Student).filter(Student.id == sid).first()
    if not s: raise HTTPException(status_code=404, detail="学员不存在")
    for k, v in data.dict().items(): setattr(s, k, v)
    db.commit(); db.refresh(s); return s

@router.delete("/{sid}")
def delete_student(sid: int, db: Session = Depends(get_db), _=require_role("admin")):
    s = db.query(Student).filter(Student.id == sid).first()
    if not s: raise HTTPException(status_code=404, detail="学员不存在")
    db.delete(s); db.commit()
    return {"message": "学员已删除"}
