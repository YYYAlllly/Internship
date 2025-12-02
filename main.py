from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from uuid import uuid4

app = FastAPI(title="用户管理API", description="内存中的用户增删改查接口（全部使用POST）")

# 内存存储
users_db = {}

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
    user_id = str(uuid4())
    new_user = User(
        id=user_id,
        name=user.name,
        email=user.email,
        age=user.age
    )
    users_db[user_id] = new_user
    return new_user

# 获取所有用户
@app.post("/users/list", response_model=List[User])
async def get_all_users():
    """获取所有用户列表"""
    return list(users_db.values())

# 根据ID获取用户
@app.post("/users/get", response_model=User)
async def get_user(request: UserGet):
    """根据ID获取单个用户"""
    user_id = request.user_id
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户不存在")
    return users_db[user_id]

# 更新用户
@app.post("/users/update", response_model=User)
async def update_user(user_update: UserUpdate):
    """更新用户信息"""
    user_id = user_update.user_id
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    existing_user = users_db[user_id]
    update_data = user_update.dict(exclude_unset=True)
    update_data.pop('user_id', None)  # 移除user_id，因为它是标识符，不是要更新的字段
    
    updated_user = existing_user.copy(update=update_data)
    users_db[user_id] = updated_user
    
    return updated_user

# 删除用户
@app.post("/users/delete", status_code=200)
async def delete_user(request: UserDelete):
    """删除用户"""
    user_id = request.user_id
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    del users_db[user_id]
    return {"message": "用户删除成功"}

# 根路径
@app.post("/")
async def root():
    """API根路径"""
    return {"message": "用户管理API", "docs": "/docs"}

