"""
FastAPI后端主程序
作用：提供RESTful API接口，包括用户登录和水果CRUD操作
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List
import os

from models import Base, engine, get_db, init_db, User, Fruit
from schemas import (
    UserLogin, LoginResponse, UserResponse,
    FruitCreate, FruitUpdate, FruitResponse,
    FruitListResponse, FruitOperationResponse
)

# 创建FastAPI应用
app = FastAPI(title="水果管理系统", version="1.0.0")

# 配置CORS，允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化数据库
init_db()

# 创建默认管理员用户
def create_default_admin():
    db = next(get_db())
    try:
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin_user = User(username="admin", password="admin123")
            db.add(admin_user)
            db.commit()
            print("✓ 默认管理员账户已创建: admin / admin123")
    finally:
        db.close()

create_default_admin()

# 挂载静态文件（HTML页面）
html_file = os.path.join(os.path.dirname(__file__), "fruit-management.html")
if os.path.exists(html_file):
    app.mount("/static", StaticFiles(directory=os.path.dirname(__file__)), name="static")


# ==================== 用户登录接口 ====================

@app.post("/api/login", response_model=LoginResponse, tags=["用户管理"])
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录接口
    - 参数: username, password
    - 返回: 登录状态和用户信息
    """
    user = db.query(User).filter(
        User.username == user_data.username,
        User.password == user_data.password
    ).first()
    
    if not user:
        return LoginResponse(
            success=False,
            message="用户名或密码错误"
        )
    
    return LoginResponse(
        success=True,
        message="登录成功",
        user=UserResponse(id=user.id, username=user.username)
    )


# ==================== 水果CRUD接口 ====================

@app.get("/api/fruits", response_model=FruitListResponse, tags=["水果管理"])
async def get_fruits(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    获取所有水果列表
    - 参数: skip(跳过条数), limit(返回条数)
    - 返回: 水果列表和总数
    """
    fruits = db.query(Fruit).offset(skip).limit(limit).all()
    total = db.query(Fruit).count()
    
    return FruitListResponse(
        success=True,
        data=[FruitResponse.from_orm(f) for f in fruits],
        total=total
    )


@app.get("/api/fruits/{fruit_id}", response_model=FruitOperationResponse, tags=["水果管理"])
async def get_fruit(fruit_id: int, db: Session = Depends(get_db)):
    """
    根据ID获取单个水果
    - 参数: fruit_id
    - 返回: 水果详情
    """
    fruit = db.query(Fruit).filter(Fruit.id == fruit_id).first()
    if not fruit:
        raise HTTPException(status_code=404, detail="水果不存在")
    
    return FruitOperationResponse(
        success=True,
        message="获取成功",
        data=FruitResponse.from_orm(fruit)
    )


@app.post("/api/fruits", response_model=FruitOperationResponse, tags=["水果管理"])
async def create_fruit(fruit_data: FruitCreate, db: Session = Depends(get_db)):
    """
    创建新水果
    - 参数: name, category, price, stock
    - 返回: 创建的水果信息
    """
    # 创建水果对象
    new_fruit = Fruit(
        name=fruit_data.name,
        category=fruit_data.category,
        price=fruit_data.price,
        stock=fruit_data.stock
    )
    
    db.add(new_fruit)
    db.commit()
    db.refresh(new_fruit)
    
    return FruitOperationResponse(
        success=True,
        message="添加成功",
        data=FruitResponse.from_orm(new_fruit)
    )


@app.put("/api/fruits/{fruit_id}", response_model=FruitOperationResponse, tags=["水果管理"])
async def update_fruit(fruit_id: int, fruit_data: FruitUpdate, db: Session = Depends(get_db)):
    """
    更新水果信息
    - 参数: fruit_id + 需要更新的字段
    - 返回: 更新后的水果信息
    """
    fruit = db.query(Fruit).filter(Fruit.id == fruit_id).first()
    if not fruit:
        raise HTTPException(status_code=404, detail="水果不存在")
    
    # 只更新提供的字段
    update_data = fruit_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(fruit, key, value)
    
    db.commit()
    db.refresh(fruit)
    
    return FruitOperationResponse(
        success=True,
        message="更新成功",
        data=FruitResponse.from_orm(fruit)
    )


@app.delete("/api/fruits/{fruit_id}", response_model=FruitOperationResponse, tags=["水果管理"])
async def delete_fruit(fruit_id: int, db: Session = Depends(get_db)):
    """
    删除水果
    - 参数: fruit_id
    - 返回: 删除状态
    """
    fruit = db.query(Fruit).filter(Fruit.id == fruit_id).first()
    if not fruit:
        raise HTTPException(status_code=404, detail="水果不存在")
    
    db.delete(fruit)
    db.commit()
    
    return FruitOperationResponse(
        success=True,
        message="删除成功"
    )


# ==================== 根路径 ====================

@app.get("/", tags=["首页"])
async def root():
    """返回HTML页面访问提示"""
    return {
        "message": "水果管理系统API",
        "docs": "/docs",
        "html": "/static/fruit-management.html"
    }


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*50)
    print("水果管理系统启动中...")
    print("="*50)
    print("API文档地址: http://localhost:8000/docs")
    print("前端页面地址: http://localhost:8000/static/fruit-management.html")
    print("默认管理员账户: admin / admin123")
    print("="*50 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
