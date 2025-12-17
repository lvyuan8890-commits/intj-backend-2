
import asyncio
import sys
from pathlib import Path
import logging
import json

# Add backend to path
sys.path.append(str(Path(__file__).parent.parent))

from app.models.user import User
from app.models.analysis_report import AnalysisReport
from app.services.intj_service import intj_service
from app.core.database import Base

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Mock DB
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_db():
    Base.metadata.create_all(bind=engine)

def verify_loop_logic():
    logger.info("Initializing Mock DB...")
    init_db()
    db = TestingSessionLocal()
    
    # Create User with High Risk Profile
    user = User(
        username="test_loop_user", 
        email="loop@test.com", 
        hashed_password="pw",
        cognitive_stats={"risk_level": "High", "score": 85}
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"Created User {user.id} with High Risk profile")
    
    # Start Training
    logger.info("Starting Training Session...")
    
    # We need to run async function synchronously-ish
    # But start_training is async.
    
    async def run_test():
        response = await intj_service.start_training(user_id=str(user.id), db=db)
        text = response.get("text", "")
        logger.info(f"Welcome Message: {text}")
        
        if "安全模式" in text:
            logger.info("✅ SUCCESS: System used profile to switch to Safety Mode.")
        else:
            logger.error(f"❌ FAILURE: Profile ignored. Message: {text}")

    asyncio.run(run_test())
    db.close()

if __name__ == "__main__":
    verify_loop_logic()
