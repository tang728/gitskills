"""
Pydantic模型定义
作用：定义API请求和响应的数据结构，用于数据验证和序列化
"""

from pydantic import BaseModel
from typing import Optional


# ==================== 用户相关 ====================

class UserLogin(BaseModel):
    """用户登录请求模型"""
    username: str
    password: str


class UserResponse(BaseModel):
    """用户响应模型"""
    id: int
    username: str
    
    class Config:
        from_attributes = True


class LoginResponse(BaseModel):
    """登录响应模型"""
    success: bool
    message: str
    user: Optional[UserResponse] = None


# ==================== 水果相关 ====================

class FruitCreate(BaseModel):
    """创建水果请求模型"""
    name: str
    category: str
    price: float
    stock: int


class FruitUpdate(BaseModel):
    """更新水果请求模型"""
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None


class FruitResponse(BaseModel):
    """水果响应模型"""
    id: int
    name: str
    category: str
    price: float
    stock: int
    
    class Config:
        from_attributes = True


class FruitListResponse(BaseModel):
    """水果列表响应模型"""
    success: bool
    data: list[FruitResponse]
    total: int


class FruitOperationResponse(BaseModel):
    """水果操作响应模型"""
    success: bool
    message: str
    data: Optional[FruitResponse] = None
