from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from uuid import uuid4
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from datetime import datetime, timedelta
from jose import JWTError, jwt
import bcrypt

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

# JWT 配置
SECRET_KEY = "your-secret-key-change-this-in-production"  # 生产环境请更改
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 * 24 * 60  # 30天

# 密码加密（直接使用 bcrypt）

# HTTP Bearer Token 安全方案
security = HTTPBearer()

# 数据库模型
class UserModel(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    age = Column(Integer, nullable=True)
    password_hash = Column(String(255), nullable=True)  # 密码哈希

# 创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="用户管理API", description="基于JWT认证的用户管理API，所有接口使用POST方法")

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

# 密码工具函数
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    try:
        if isinstance(hashed_password, str):
            hashed_password = hashed_password.encode('utf-8')
        if isinstance(plain_password, str):
            plain_password = plain_password.encode('utf-8')
        return bcrypt.checkpw(plain_password, hashed_password)
    except Exception as e:
        print(f"密码验证错误: {e}")
        return False

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    try:
        if isinstance(password, str):
            password = password.encode('utf-8')
        # bcrypt 限制密码长度为 72 字节
        if len(password) > 72:
            password = password[:72]
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password, salt)
        return hashed.decode('utf-8')
    except Exception as e:
        print(f"密码哈希错误: {e}")
        raise

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建 JWT token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """从 JWT token 获取当前用户ID"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        return user_id
    except JWTError as e:
        print(f"JWT 解码错误: {e}")
        raise credentials_exception

# 用户模型
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str  # 添加密码字段
    age: Optional[int] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    age: Optional[int] = None

class User(BaseModel):
    id: str
    name: str
    email: str
    age: Optional[int] = None

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

# 用户注册
@app.post("/users/register", response_model=User, status_code=201)
async def register_user(user: UserCreate):
    """注册新用户"""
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
            age=user.age,
            password_hash=get_password_hash(user.password)
        )
        db.add(db_user)
        db.flush()
        
        return User(
            id=db_user.id,
            name=db_user.name,
            email=db_user.email,
            age=db_user.age
        )

# 用户登录
@app.post("/users/login", response_model=Token)
async def login_user(user_login: UserLogin):
    """用户登录，返回 JWT token"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.email == user_login.email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="邮箱或密码错误"
            )
        
        if not user.password_hash or not verify_password(user_login.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="邮箱或密码错误"
            )
        
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.id}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}

# 获取当前用户信息
@app.post("/users/me", response_model=User)
async def get_current_user_info(current_user_id: str = Depends(get_current_user)):
    """获取当前登录用户信息（需要 JWT token）"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == current_user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return User(
            id=user.id,
            name=user.name,
            email=user.email,
            age=user.age
        )

# 获取所有用户（需要认证）
@app.post("/users/list", response_model=List[User])
async def get_all_users(current_user_id: str = Depends(get_current_user)):
    """获取所有用户列表（需要 JWT token）"""
    with get_db() as db:
        users = db.query(UserModel).all()
        return [User(
            id=user.id,
            name=user.name,
            email=user.email,
            age=user.age
        ) for user in users]

# 更新当前用户信息
@app.post("/users/update", response_model=User)
async def update_user(
    user_update: UserUpdate,
    current_user_id: str = Depends(get_current_user)
):
    """更新当前登录用户信息（需要 JWT token）"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == current_user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        # 更新字段
        update_data = user_update.dict(exclude_unset=True)
        if 'email' in update_data:
            # 检查新邮箱是否已被其他用户使用
            existing_user = db.query(UserModel).filter(
                UserModel.email == update_data['email'],
                UserModel.id != current_user_id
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

# 删除当前用户
@app.post("/users/delete", status_code=200)
async def delete_user(current_user_id: str = Depends(get_current_user)):
    """删除当前登录用户（需要 JWT token）"""
    with get_db() as db:
        user = db.query(UserModel).filter(UserModel.id == current_user_id).first()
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

