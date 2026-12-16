import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.models import UserRecord, LoginSession
from app.core.security import COOKIE_NAME, hash_password, verify_password, new_session, current_user, require_admin, enforce_same_origin
router=APIRouter()
class LoginInput(BaseModel):
    username:str=Field(min_length=3,max_length=80)
    password:str=Field(min_length=12,max_length=200)
class PasswordChange(BaseModel):
    current_password:str=Field(min_length=12,max_length=200)
    new_password:str=Field(min_length=12,max_length=200)
class UserInput(BaseModel):
    username:str=Field(min_length=3,max_length=80)
    password:str=Field(min_length=12,max_length=200)
    role:str=Field(pattern="^(user|admin)$")
@router.post("/login")
def login(payload:LoginInput,request:Request,response:Response,db:Session=Depends(get_db)):
    enforce_same_origin(request)
    user=db.query(UserRecord).filter_by(username=payload.username).first()
    if not user or not user.is_active or not verify_password(payload.password,user.password_hash):
        raise HTTPException(status_code=401,detail="اسم المستخدم أو كلمة المرور غير صحيحة")
    raw=new_session(db,user)
    response.set_cookie(COOKIE_NAME,raw,httponly=True,secure=True,samesite="strict",max_age=43200,path="/")
    return {"message":"تم تسجيل الدخول","role":user.role,"username":user.username}
@router.post("/logout")
def logout(request:Request,response:Response,db:Session=Depends(get_db)):
    enforce_same_origin(request)
    raw=request.cookies.get(COOKIE_NAME)
    if raw:
        db.query(LoginSession).filter_by(token_hash=hashlib.sha256(raw.encode()).hexdigest()).delete()
        db.commit()
    response.delete_cookie(COOKIE_NAME,path="/",secure=True,httponly=True,samesite="strict")
    return {"message":"تم تسجيل الخروج"}
@router.get("/me")
def me(user:UserRecord=Depends(current_user)):
    return {"id":user.id,"username":user.username,"role":user.role}
@router.post("/change-password")
def change_password(payload:PasswordChange,request:Request,db:Session=Depends(get_db),user:UserRecord=Depends(current_user)):
    enforce_same_origin(request)
    if not verify_password(payload.current_password,user.password_hash):
        raise HTTPException(status_code=403,detail="كلمة المرور الحالية غير صحيحة")
    user.password_hash=hash_password(payload.new_password)
    raw=request.cookies.get(COOKIE_NAME)
    digest=hashlib.sha256(raw.encode()).hexdigest() if raw else ""
    db.query(LoginSession).filter(LoginSession.user_id==user.id,LoginSession.token_hash!=digest).delete()
    db.commit()
    return {"message":"تم تغيير كلمة المرور وإغلاق الجلسات الأخرى"}
@router.post("/users")
def create_user(payload:UserInput,request:Request,db:Session=Depends(get_db),admin:UserRecord=Depends(require_admin)):
    enforce_same_origin(request)
    if db.query(UserRecord).filter_by(username=payload.username).first(): raise HTTPException(status_code=409,detail="اسم المستخدم مستخدم")
    user=UserRecord(username=payload.username,password_hash=hash_password(payload.password),role=payload.role)
    db.add(user);db.commit();db.refresh(user)
    return {"id":user.id,"username":user.username,"role":user.role}
@router.get("/users")
def list_users(db:Session=Depends(get_db),admin:UserRecord=Depends(require_admin)):
    rows=db.query(UserRecord).order_by(UserRecord.id).all()
    return {"users":[{"id":u.id,"username":u.username,"role":u.role,"is_active":u.is_active} for u in rows]}
@router.patch("/users/{user_id}/disable")
def disable_user(user_id:int,request:Request,db:Session=Depends(get_db),admin:UserRecord=Depends(require_admin)):
    enforce_same_origin(request)
    user=db.get(UserRecord,user_id)
    if not user: raise HTTPException(status_code=404,detail="المستخدم غير موجود")
    if user.id==admin.id: raise HTTPException(status_code=400,detail="لا يمكن تعطيل حسابك الحالي")
    user.is_active=False;db.query(LoginSession).filter_by(user_id=user.id).delete();db.commit()
    return {"id":user.id,"is_active":False}
