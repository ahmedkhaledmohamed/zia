from gateway.db.session import SessionLocal, engine
from gateway.db.base import Base
from gateway.db.models import User, Household

def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        u = User(apple_sub="demo-apple-sub")
        db.add(u); db.commit(); db.refresh(u)
        h = Household(user_id=u.id, prefs={
            "adults": 2,
            "kidsAges": [4, 1],
            "allergies": ["nuts"],
            "cuisines": ["mediterranean","italian"]
        })
        db.add(h); db.commit()
        print(f"Seeded user #{u.id} with household.")
    finally:
        db.close()

if __name__ == "__main__":
    run()
