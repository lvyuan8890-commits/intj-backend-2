from fastapi import APIRouter
from app.api.v1.endpoints import chat, intj, auth, conversation, training, live_chat, cognitive, subscription, onboarding, progress, achievement, love_mentor, wx_auth

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(conversation.router, tags=["conversations"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(intj.router, prefix="/intj", tags=["intj"])
api_router.include_router(training.router, prefix="/training", tags=["training"])
api_router.include_router(live_chat.router, prefix="/live-chat", tags=["live-chat"])
api_router.include_router(cognitive.router, prefix="/cognitive", tags=["cognitive"])
api_router.include_router(subscription.router, prefix="/subscription", tags=["subscription"])
api_router.include_router(onboarding.router, prefix="/onboarding", tags=["onboarding"])
api_router.include_router(progress.router, prefix="/progress", tags=["progress"])
api_router.include_router(achievement.router, prefix="/achievement", tags=["achievement"])
api_router.include_router(love_mentor.router, prefix="/love", tags=["love-mentor"])
api_router.include_router(wx_auth.router, prefix="/wx", tags=["wechat"])


