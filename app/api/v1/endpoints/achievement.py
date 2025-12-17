# -*- coding: utf-8 -*-
"""
Achievement API - 成就系统接口
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import logging
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)


# 成就定义
ACHIEVEMENTS = {
    "first_diagnosis": {
        "id": "first_diagnosis",
        "name": "认知觉醒",
        "description": "完成首次认知诊断",
        "icon": "🎯",
        "points": 20
    },
    "first_chat": {
        "id": "first_chat",
        "name": "对话启程",
        "description": "完成第一次AI对话",
        "icon": "💬",
        "points": 10
    },
    "insight_hunter": {
        "id": "insight_hunter",
        "name": "洞察猎人",
        "description": "完成3次对话分析",
        "icon": "🔍",
        "points": 30
    },
    "action_taker": {
        "id": "action_taker",
        "name": "行动派",
        "description": "完成5个待办事项",
        "icon": "✅",
        "points": 25
    },
    "streak_3": {
        "id": "streak_3",
        "name": "三日坚持",
        "description": "连续3天使用应用",
        "icon": "🔥",
        "points": 30
    },
    "streak_7": {
        "id": "streak_7",
        "name": "周度达人",
        "description": "连续7天使用应用",
        "icon": "⭐",
        "points": 50
    },
    "blind_spot_finder": {
        "id": "blind_spot_finder",
        "name": "盲点发现者",
        "description": "在对话分析中发现认知盲点",
        "icon": "👁️",
        "points": 20
    },
    "strategic_thinker": {
        "id": "strategic_thinker",
        "name": "战略思考者",
        "description": "战略思维分数达到80分",
        "icon": "🧠",
        "points": 40
    }
}


# 内存存储（生产环境应使用数据库）
user_achievements_store = {}
user_stats_store = {}


class AchievementResponse(BaseModel):
    """成就响应"""
    id: str
    name: str
    description: str
    icon: str
    points: int
    unlocked: bool
    unlocked_at: Optional[str] = None


class AllAchievementsResponse(BaseModel):
    """所有成就响应"""
    achievements: List[AchievementResponse]
    total_unlocked: int
    total_points: int


class UnlockRequest(BaseModel):
    """解锁请求"""
    achievement_id: str


class UnlockResponse(BaseModel):
    """解锁响应"""
    success: bool
    achievement: Optional[AchievementResponse] = None
    message: str
    new_unlock: bool


class CheckProgressRequest(BaseModel):
    """检查进度请求"""
    action: str  # chat, analysis, todo_complete, daily_login
    count: Optional[int] = 1


class CheckProgressResponse(BaseModel):
    """检查进度响应"""
    new_achievements: List[AchievementResponse]
    message: str


@router.get("/list", response_model=AllAchievementsResponse)
async def get_achievements(user_id: Optional[str] = "default"):
    """
    获取用户所有成就
    """
    try:
        user_achievements = user_achievements_store.get(user_id, {})
        
        achievements = []
        total_points = 0
        
        for ach_id, ach_data in ACHIEVEMENTS.items():
            unlocked = ach_id in user_achievements
            unlocked_at = user_achievements.get(ach_id) if unlocked else None
            
            achievements.append(AchievementResponse(
                id=ach_data["id"],
                name=ach_data["name"],
                description=ach_data["description"],
                icon=ach_data["icon"],
                points=ach_data["points"],
                unlocked=unlocked,
                unlocked_at=unlocked_at
            ))
            
            if unlocked:
                total_points += ach_data["points"]
        
        return AllAchievementsResponse(
            achievements=achievements,
            total_unlocked=len(user_achievements),
            total_points=total_points
        )
        
    except Exception as e:
        logger.error(f"Get achievements error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/unlock", response_model=UnlockResponse)
async def unlock_achievement(request: UnlockRequest, user_id: Optional[str] = "default"):
    """
    解锁成就
    """
    try:
        ach_id = request.achievement_id
        
        if ach_id not in ACHIEVEMENTS:
            return UnlockResponse(
                success=False,
                message=f"Achievement {ach_id} not found",
                new_unlock=False
            )
        
        # 初始化用户成就
        if user_id not in user_achievements_store:
            user_achievements_store[user_id] = {}
        
        # 检查是否已解锁
        if ach_id in user_achievements_store[user_id]:
            ach_data = ACHIEVEMENTS[ach_id]
            return UnlockResponse(
                success=True,
                achievement=AchievementResponse(
                    id=ach_data["id"],
                    name=ach_data["name"],
                    description=ach_data["description"],
                    icon=ach_data["icon"],
                    points=ach_data["points"],
                    unlocked=True,
                    unlocked_at=user_achievements_store[user_id][ach_id]
                ),
                message="Achievement already unlocked",
                new_unlock=False
            )
        
        # 解锁成就
        unlock_time = datetime.now().isoformat()
        user_achievements_store[user_id][ach_id] = unlock_time
        
        ach_data = ACHIEVEMENTS[ach_id]
        return UnlockResponse(
            success=True,
            achievement=AchievementResponse(
                id=ach_data["id"],
                name=ach_data["name"],
                description=ach_data["description"],
                icon=ach_data["icon"],
                points=ach_data["points"],
                unlocked=True,
                unlocked_at=unlock_time
            ),
            message=f"🎉 成就解锁: {ach_data['name']}",
            new_unlock=True
        )
        
    except Exception as e:
        logger.error(f"Unlock achievement error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-progress", response_model=CheckProgressResponse)
async def check_progress(request: CheckProgressRequest, user_id: Optional[str] = "default"):
    """
    检查进度并自动解锁成就
    """
    try:
        # 初始化用户统计
        if user_id not in user_stats_store:
            user_stats_store[user_id] = {
                "chat_count": 0,
                "analysis_count": 0,
                "todo_complete_count": 0,
                "daily_login_streak": 0,
                "last_login_date": None
            }
        
        stats = user_stats_store[user_id]
        new_achievements = []
        
        # 更新统计
        if request.action == "chat":
            stats["chat_count"] += request.count
        elif request.action == "analysis":
            stats["analysis_count"] += request.count
        elif request.action == "todo_complete":
            stats["todo_complete_count"] += request.count
        elif request.action == "daily_login":
            today = datetime.now().date().isoformat()
            if stats["last_login_date"] != today:
                if stats["last_login_date"] == (datetime.now().date().isoformat()):
                    stats["daily_login_streak"] += 1
                else:
                    stats["daily_login_streak"] = 1
                stats["last_login_date"] = today
        
        # 检查成就解锁条件
        if user_id not in user_achievements_store:
            user_achievements_store[user_id] = {}
        
        ach_store = user_achievements_store[user_id]
        
        # 第一次对话
        if stats["chat_count"] >= 1 and "first_chat" not in ach_store:
            ach_store["first_chat"] = datetime.now().isoformat()
            new_achievements.append(create_ach_response("first_chat", ach_store))
        
        # 洞察猎人 - 3次分析
        if stats["analysis_count"] >= 3 and "insight_hunter" not in ach_store:
            ach_store["insight_hunter"] = datetime.now().isoformat()
            new_achievements.append(create_ach_response("insight_hunter", ach_store))
        
        # 行动派 - 5个待办
        if stats["todo_complete_count"] >= 5 and "action_taker" not in ach_store:
            ach_store["action_taker"] = datetime.now().isoformat()
            new_achievements.append(create_ach_response("action_taker", ach_store))
        
        # 连续登录
        if stats["daily_login_streak"] >= 3 and "streak_3" not in ach_store:
            ach_store["streak_3"] = datetime.now().isoformat()
            new_achievements.append(create_ach_response("streak_3", ach_store))
        
        if stats["daily_login_streak"] >= 7 and "streak_7" not in ach_store:
            ach_store["streak_7"] = datetime.now().isoformat()
            new_achievements.append(create_ach_response("streak_7", ach_store))
        
        message = ""
        if new_achievements:
            names = ", ".join([a.name for a in new_achievements])
            message = f"🎉 解锁新成就: {names}"
        else:
            message = "继续努力，解锁更多成就！"
        
        return CheckProgressResponse(
            new_achievements=new_achievements,
            message=message
        )
        
    except Exception as e:
        logger.error(f"Check progress error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def create_ach_response(ach_id: str, ach_store: dict) -> AchievementResponse:
    """创建成就响应"""
    ach_data = ACHIEVEMENTS[ach_id]
    return AchievementResponse(
        id=ach_data["id"],
        name=ach_data["name"],
        description=ach_data["description"],
        icon=ach_data["icon"],
        points=ach_data["points"],
        unlocked=True,
        unlocked_at=ach_store.get(ach_id)
    )


# 排行榜API
leaderboard_store = []


class LeaderboardEntry(BaseModel):
    """排行榜条目"""
    rank: int
    user_id: str
    nickname: str
    score: int
    level: str
    achievement_count: int


class LeaderboardResponse(BaseModel):
    """排行榜响应"""
    entries: List[LeaderboardEntry]
    my_rank: Optional[int] = None
    total_users: int


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(user_id: Optional[str] = "default"):
    """
    获取排行榜
    
    简化版排行榜，基于内存存储
    """
    try:
        # 模拟排行榜数据
        mock_entries = [
            LeaderboardEntry(rank=1, user_id="u1", nickname="思维大师", score=520, level="认知掌控者", achievement_count=8),
            LeaderboardEntry(rank=2, user_id="u2", nickname="逻辑王者", score=380, level="战略观察家", achievement_count=6),
            LeaderboardEntry(rank=3, user_id="u3", nickname="洞察者", score=245, level="逻辑建筑师", achievement_count=5),
            LeaderboardEntry(rank=4, user_id="u4", nickname="觉醒者", score=120, level="思维觉醒者", achievement_count=3),
            LeaderboardEntry(rank=5, user_id="u5", nickname="探索者", score=85, level="思维觉醒者", achievement_count=2),
        ]
        
        # 计算用户排名（模拟）
        my_rank = 6  # 默认第6名
        
        return LeaderboardResponse(
            entries=mock_entries,
            my_rank=my_rank,
            total_users=100
        )
        
    except Exception as e:
        logger.error(f"Get leaderboard error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
