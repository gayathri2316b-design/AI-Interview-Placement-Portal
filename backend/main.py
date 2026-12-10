import json
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from pydantic import BaseModel

from backend.database import engine, SessionLocal
from backend.models import User, Question, Test, Result, TestResponse
from backend.schemas import UserCreate, UserLogin


# ==========================================
# 1. FASTAPI APPLICATION
# ==========================================

app = FastAPI(title="AI Interview Placement Portal")


# ==========================================
# 2. PYDANTIC MODELS
# ==========================================

class AnswerSubmission(BaseModel):
    answer: str


class TestAnswer(BaseModel):
    ques_id: int
    selected_answer: str | None = None


class TestSubmission(BaseModel):
    answers: list[TestAnswer]


# ==========================================
# 3. CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 4. DATABASE SESSION
# ==========================================

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# ==========================================
# 5. PASSWORD CONFIGURATION
# ==========================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(
        plain_password,
        hashed_password
    )


# ==========================================
# 6. JWT CONFIGURATION
# ==========================================

SECRET_KEY = "replace-this-with-a-random-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# ==========================================
# 7. AUTHENTICATION
# ==========================================

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

        user_id = int(user_id)

    except (JWTError, ValueError, TypeError):

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    current_user = db.query(User).filter(
        User.user_id == user_id
    ).first()

    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return current_user


# ==========================================
# 8. HOME API
# ==========================================

@app.get("/")
def welcome():

    return {
        "message": "AI Interview Placement Portal API is running!"
    }


# ==========================================
# 9. DATABASE TEST API
# ==========================================

@app.get("/db-test")
def database_test():

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT
                    current_database(),
                    current_schema(),
                    COUNT(*)
                FROM public.users
            """)
        )

        row = result.fetchone()

        return {
            "database": row[0],
            "schema": row[1],
            "users_count": row[2]
        }


# ==========================================
# 10. SIGNUP API
# ==========================================

@app.post("/signup")
def signup(
    user: UserCreate,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    try:

        new_user_id = db.execute(
            text(
                "SELECT nextval('public.users_user_id_seq')"
            )
        ).scalar_one()

        hashed_password = pwd_context.hash(
            user.password
        )

        new_user = User(
            user_id=new_user_id,
            name=user.name,
            email=user.email,
            password_hash=hashed_password
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "message": "User registered successfully",
            "user_id": new_user.user_id,
            "name": new_user.name,
            "email": new_user.email
        }

    except SQLAlchemyError as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )


# ==========================================
# 11. LOGIN API
# ==========================================

@app.post("/login")
def login(
    user: UserLogin,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not existing_user:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        user.password,
        existing_user.password_hash
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(existing_user.user_id)
    })

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": existing_user.user_id,
        "name": existing_user.name
    }


# ==========================================
# 12. CURRENT USER API
# ==========================================

@app.get("/me")
def read_me(
    current_user: User = Depends(get_current_user)
):

    return {
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email
    }


# ==========================================
# 13. GET ALL QUESTIONS
# ==========================================

@app.get("/api/questions")
def get_questions(
    db: Session = Depends(get_db)
):

    questions = db.query(Question).all()

    return [
        {
            "ques_id": q.ques_id,
            "category_id": q.category_id,
            "ques_txt": q.ques_txt,
            "difficulty": q.difficulty
        }
        for q in questions
    ]


# ==========================================
# 14. CHECK ANSWER API
# ==========================================

@app.post("/api/questions/{ques_id}/check")
def check_answer(
    ques_id: int,
    submission: AnswerSubmission,
    db: Session = Depends(get_db)
):

    question = db.query(Question).filter(
        Question.ques_id == ques_id
    ).first()

    if question is None:

        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    is_correct = (
        submission.answer.strip().lower()
        == question.crt_ans.strip().lower()
    )

    return {
        "ques_id": ques_id,
        "is_correct": is_correct,
        "message": (
            "Correct answer!"
            if is_correct
            else "Incorrect answer. Try again!"
        )
    }


# ==========================================
# 15. GET TEST QUESTIONS
# ==========================================

@app.get("/api/test-questions")
def get_test_questions(
    db: Session = Depends(get_db)
):

    questions = db.query(Question).filter(
        Question.option_a.isnot(None),
        Question.option_b.isnot(None),
        Question.option_c.isnot(None),
        Question.option_d.isnot(None)
    ).order_by(Question.ques_id).all()

    return [
        {
            "ques_id": q.ques_id,
            "category_id": q.category_id,
            "ques_txt": q.ques_txt,
            "difficulty": q.difficulty,
            "options": [
                q.option_a,
                q.option_b,
                q.option_c,
                q.option_d
            ]
        }
        for q in questions
    ]


@app.post("/api/test-submit")
def submit_test(
    submission: TestSubmission,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        score = 0
        submitted_answers = []
        response_records = []
        seen_questions = set()

        if not submission.answers:
            raise HTTPException(
                status_code=400,
                detail="No answers submitted"
            )

        # Calculate score and prepare responses
        for item in submission.answers:

            if item.ques_id in seen_questions:
                raise HTTPException(
                    status_code=400,
                    detail=f"Duplicate question: {item.ques_id}"
                )

            seen_questions.add(item.ques_id)

            question = db.query(Question).filter(
                Question.ques_id == item.ques_id
            ).first()

            if question is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Question {item.ques_id} not found"
                )

            selected = (item.selected_answer or "").strip()
            correct = question.crt_ans.strip()

            is_correct = selected.lower() == correct.lower()

            if is_correct:
                score += 1

            submitted_answers.append({
                "ques_id": item.ques_id,
                "selected_answer": selected
            })

            response_records.append(
                TestResponse(
                    ques_id=item.ques_id,
                    selected_answer=selected,
                    is_correct=is_correct
                )
            )

        # Create test record
        new_test = Test(
            user_id=current_user.user_id,
            user_ans=json.dumps(submitted_answers),
            started_at=datetime.utcnow(),
            ended_at=datetime.utcnow()
        )

        db.add(new_test)
        db.flush()

        # Save individual answers
        for response in response_records:
            response.test_id = new_test.test_id

        db.add_all(response_records)

        # Create result record
        new_result = Result(
            test_id=new_test.test_id,
            user_id=current_user.user_id,
            test_score=score,
            feedback=f"You answered {score} out of {len(submission.answers)} questions correctly."
        )

        db.add(new_result)
        db.commit()

        db.refresh(new_test)
        db.refresh(new_result)

        return {
            "message": "Test submitted successfully",
            "test_id": new_test.test_id,
            "result_id": new_result.result_id,
            "total_questions": len(submission.answers),
            "correct_answers": score,
            "score": score
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
