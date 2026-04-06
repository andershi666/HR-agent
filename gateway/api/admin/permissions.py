"""
权限管理 API - RBAC + AI 操作边界
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


# ==================== 数据模型 ====================

class RoleBase(BaseModel):
    """角色基础模型"""
    id: str
    name: str
    description: str
    level: int = 3
    enabled: bool = True
    permissions: List[str] = []


class AIBoundaryConfig(BaseModel):
    """AI 操作边界配置"""
    allowedData: List[str] = []
    enableDesensitization: bool = True
    allowedOperations: List[str] = []
    confirmationRequired: List[str] = []
    batchThreshold: int = 50
    forbiddenScopes: List[str] = []
    enableAudit: bool = True
    enableAlert: bool = True
    alertReceivers: List[str] = []


class UserPermission(BaseModel):
    """用户权限"""
    userId: str
    username: str
    role: str
    department: str
    aiLimitLevel: int
    lastActive: Optional[str] = None


# ==================== 模拟数据 ====================

# 角色列表
ROLES_DATA = {
    "hr_admin": {
        "id": "hr_admin",
        "name": "HR管理员",
        "description": "人力资源管理员，拥有HR模块全部权限",
        "level": 1,
        "permissions": ["read", "write", "delete", "manage"],
        "enabled": True
    },
    "hr_staff": {
        "id": "hr_staff",
        "name": "HR专员",
        "description": "人力资源专员，拥有基础HR操作权限",
        "level": 3,
        "permissions": ["read", "write"],
        "enabled": True
    },
    "employee": {
        "id": "employee",
        "name": "普通员工",
        "description": "普通员工，只能查看个人信息",
        "level": 5,
        "permissions": ["read"],
        "enabled": True
    },
    "system_admin": {
        "id": "system_admin",
        "name": "系统管理员",
        "description": "系统管理员，拥有全部系统权限",
        "level": 1,
        "permissions": ["read", "write", "delete", "manage", "admin"],
        "enabled": True
    }
}

# AI 边界配置
AI_BOUNDARY_DATA = {
    "allowedData": ["employee_basic", "attendance", "performance"],
    "enableDesensitization": True,
    "allowedOperations": ["query", "create", "update"],
    "confirmationRequired": ["create", "update", "delete"],
    "batchThreshold": 50,
    "forbiddenScopes": ["salary_adjustment", "employee_termination"],
    "enableAudit": True,
    "enableAlert": True,
    "alertReceivers": ["hr_admin", "security_officer"]
}

# 用户列表
USERS_DATA = [
    {
        "userId": "U001",
        "username": "zhang.san",
        "role": "hr_admin",
        "department": "人力资源部",
        "aiLimitLevel": 1,
        "lastActive": "2026-04-06T00:30:00"
    },
    {
        "userId": "U002",
        "username": "li.si",
        "role": "hr_staff",
        "department": "人力资源部",
        "aiLimitLevel": 3,
        "lastActive": "2026-04-05T18:45:00"
    },
    {
        "userId": "U003",
        "username": "wang.wu",
        "role": "employee",
        "department": "技术部",
        "aiLimitLevel": 5,
        "lastActive": "2026-04-05T16:20:00"
    }
]


# ==================== API 路由 ====================

@router.get("/roles")
async def list_roles(token: str = Depends(security)) -> Dict[str, Any]:
    """获取角色列表"""
    roles_list = list(ROLES_DATA.values())
    return {
        "total": len(roles_list),
        "roles": roles_list
    }


@router.get("/roles/{role_id}")
async def get_role(role_id: str, token: str = Depends(security)) -> Dict[str, Any]:
    """获取单个角色详情"""
    if role_id not in ROLES_DATA:
        raise HTTPException(status_code=404, detail="角色不存在")
    return ROLES_DATA[role_id]


@router.post("/roles")
async def create_role(role: RoleBase, token: str = Depends(security)) -> Dict[str, Any]:
    """创建新角色"""
    if role.id in ROLES_DATA:
        raise HTTPException(status_code=400, detail="角色ID已存在")
    
    ROLES_DATA[role.id] = role.dict()
    return {"message": "角色创建成功", "role": role.dict()}


@router.put("/roles/{role_id}")
async def update_role(role_id: str, role: RoleBase, token: str = Depends(security)) -> Dict[str, Any]:
    """更新角色"""
    if role_id not in ROLES_DATA:
        raise HTTPException(status_code=404, detail="角色不存在")
    
    ROLES_DATA[role_id] = role.dict()
    return {"message": "角色更新成功", "role": role.dict()}


@router.delete("/roles/{role_id}")
async def delete_role(role_id: str, token: str = Depends(security)) -> Dict[str, Any]:
    """删除角色"""
    if role_id not in ROLES_DATA:
        raise HTTPException(status_code=404, detail="角色不存在")
    
    del ROLES_DATA[role_id]
    return {"message": "角色删除成功"}


@router.get("/ai-boundary")
async def get_ai_boundary(token: str = Depends(security)) -> Dict[str, Any]:
    """获取 AI 操作边界配置"""
    return AI_BOUNDARY_DATA


@router.put("/ai-boundary")
async def update_ai_boundary(config: AIBoundaryConfig, token: str = Depends(security)) -> Dict[str, Any]:
    """更新 AI 操作边界配置"""
    global AI_BOUNDARY_DATA
    AI_BOUNDARY_DATA = config.dict()
    return {"message": "AI操作边界配置已更新", "config": config.dict()}


@router.get("/users")
async def list_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    token: str = Depends(security)
) -> Dict[str, Any]:
    """获取用户列表"""
    users_list = USERS_DATA
    
    # 搜索过滤
    if search:
        users_list = [
            u for u in users_list
            if search in u["username"] or search in u["userId"]
        ]
    
    # 角色过滤
    if role:
        users_list = [u for u in users_list if u["role"] == role]
    
    return {
        "total": len(users_list),
        "users": users_list
    }


@router.get("/users/{user_id}")
async def get_user_permission(user_id: str, token: str = Depends(security)) -> Dict[str, Any]:
    """获取用户权限详情"""
    user = next((u for u in USERS_DATA if u["userId"] == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 获取角色详情
    role_info = ROLES_DATA.get(user["role"], {})
    
    return {
        "user": user,
        "role": role_info,
        "ai_limit_level": user["aiLimitLevel"]
    }