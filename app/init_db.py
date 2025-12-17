from app.core.database import engine, Base
from app.models.conversation import ConversationLog

# Import all models here to ensure they are registered with Base.metadata

def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

if __name__ == "__main__":
    init_db()
