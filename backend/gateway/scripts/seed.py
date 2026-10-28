from gateway.db.session import SessionLocal, engine
from gateway.db.base import Base

def run():
    Base.metadata.create_all(bind=engine)
    print("DB initialized.")

if __name__ == "__main__":
    run()
