from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from uuid import uuid4
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager

# MySQL 数据库配置
import os
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "root123")  # 默认密码
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "userdb")

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"

# 创建数据库引擎
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300)

# 测试数据库连接
try:
    with engine.connect() as conn:
        print(f"✓ 数据库连接成功: {DB_HOST}:{DB_PORT}/{DB_NAME}")
except Exception as e:
    print(f"✗ 数据库连接失败: {e}")
    print(f"  连接字符串: mysql+pymysql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}")

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()

# 数据库模型
class UserModel(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    age = Column(Integer, nullable=True)

# 创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="用户管理API", description="MySQL数据库中的用户增删改查接口（全部使用POST）")

# 数据库会话依赖
@contextmanager
def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# 用户模型
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    age: Optional[int] = None

class UserUpdate(BaseModel):
    user_id: str
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    age: Optional[int] = None

class UserGet(BaseModel):
    user_id: str

class UserDelete(BaseModel):
    user_id: str

class User(BaseModel):
    id: str
    name: str
    email: str
    age: Optional[int] = None

# 创建用户
@app.post("/users/create", response_model=User, status_code=201)
async def create_user(user: UserCreate):
    """创建新用户"""
    with get_db() as db:
        # 检查邮箱是否已存在
        existing_user = db.query(UserModel).filter(UserModel.email == user.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="该邮箱已被使用")
        
        user_id = str(uuid4())
        db_user = UserModel(
            id=user_id,
            name=user.name,
            email=user.email,
            age=user.age
        )
        db.add(db_user)
        db.flush()
        
        return User(
            id=db_user.id,
            name=db_user.name,
            email=db_user.email,
            age=db_user.age
        )

# 获取所有用户
@app.post("/users/list", response_model=List[User])
async def get_all_users():
    """获取所有用户列表"""
    with get_db() as db:
        users = db.query(UserModel).all()
        return [User(
            id=user.id,
            name=user.name,
            email=user.email,
            age=user.age
        ) for user in users]

# 根据ID获取用户
@app.post("/users/get", response_model=User)
async def get_user(request: UserGet):
    """根据ID获取单个用户"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == request.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return User(
            id=user.id,
            name=user.name,
            email=user.email,
            age=user.age
        )

# 更新用户
@app.post("/users/update", response_model=User)
async def update_user(user_update: UserUpdate):
    """更新用户信息"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == user_update.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        # 更新字段
        update_data = user_update.dict(exclude_unset=True)
        if 'email' in update_data:
            # 检查新邮箱是否已被其他用户使用
            existing_user = db.query(UserModel).filter(
                UserModel.email == update_data['email'],
                UserModel.id != user_update.user_id
            ).first()
            if existing_user:
                raise HTTPException(status_code=400, detail="该邮箱已被其他用户使用")
            user.email = update_data['email']
        
        if 'name' in update_data:
            user.name = update_data['name']
        if 'age' in update_data:
            user.age = update_data['age']
        
        db.flush()
        
        return User(
            id=user.id,
            name=user.name,
            email=user.email,
            age=user.age
        )

# 删除用户
@app.post("/users/delete", status_code=200)
async def delete_user(request: UserDelete):
    """删除用户"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == request.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        db.delete(user)
        db.flush()
        return {"message": "用户删除成功"}

# 根路径
@app.post("/")
async def root():
    """API根路径"""
    return {"message": "用户管理API", "docs": "/docs"}

