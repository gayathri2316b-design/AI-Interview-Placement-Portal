
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Sequence,
    ForeignKey,
    Text,
    Boolean
)
from sqlalchemy.sql import func

from backend.database import Base


user_id_seq = Sequence(
    "users_user_id_seq",
    schema="public",
)


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    user_id = Column(
        Integer,
        user_id_seq,
        primary_key=True,
        server_default=user_id_seq.next_value(),
    )

    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)

    created_at = Column(
        DateTime,
        server_default=func.now(),
    )

    password_hash = Column(String(255), nullable=False)


class Category(Base):
    __tablename__ = "category"
    __table_args__ = {"schema": "public"}

    category_id = Column(Integer, primary_key=True)
    category_name = Column(String(100), nullable=False)

    parent_id = Column(
        Integer,
        ForeignKey("public.category.category_id"),
        nullable=True,
    )


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = {"schema": "public"}

    ques_id = Column(Integer, primary_key=True, index=True)

    category_id = Column(
        Integer,
        ForeignKey("public.category.category_id"),
        nullable=True,
    )

    ques_txt = Column(Text, nullable=False)
    crt_ans = Column(Text, nullable=False)
    difficulty = Column(String(10), nullable=True)

    option_a = Column(Text, nullable=True)
    option_b = Column(Text, nullable=True)
    option_c = Column(Text, nullable=True)
    option_d = Column(Text, nullable=True)


# Sequences
test_id_seq = Sequence("test_test_id_seq", schema="public")
test_ques_id_seq = Sequence("test_question_test_ques_id_seq", schema="public")
result_id_seq = Sequence("result_result_id_seq", schema="public")


class Test(Base):
    __tablename__ = "test"
    __table_args__ = {"schema": "public"}

    test_id = Column(
        Integer,
        test_id_seq,
        primary_key=True,
        server_default=test_id_seq.next_value()
    )

    user_id = Column(Integer, ForeignKey("public.users.user_id"))
    user_ans = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)


class TestQuestion(Base):
    __tablename__ = "test_question"
    __table_args__ = {"schema": "public"}

    test_ques_id = Column(Integer, primary_key=True)

    test_id = Column(
        Integer,
        ForeignKey("public.test.test_id")
    )

    ques_id = Column(
        Integer,
        ForeignKey("public.questions.ques_id")
    )

    title = Column(String(100), nullable=True)


class Result(Base):
    __tablename__ = "result"
    __table_args__ = {"schema": "public"}

    result_id = Column(
        Integer,
        result_id_seq,
        primary_key=True,
        server_default=result_id_seq.next_value()
    )

    user_id = Column(Integer, ForeignKey("public.users.user_id"))
    test_id = Column(Integer, ForeignKey("public.test.test_id"))
    interview_id = Column(
        Integer,
        ForeignKey("public.mockinterview.interview_id"),
        nullable=True
    )

    test_score = Column(Integer, nullable=True)
    interview_score = Column(Integer, nullable=True)
    feedback = Column(Text, nullable=True)

class TestResponse(Base):
    __tablename__ = "test_response"
    __table_args__ = {"schema": "public"}

    response_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    test_id = Column(
        Integer,
        ForeignKey("public.test.test_id"),
        nullable=False
    )

    ques_id = Column(
        Integer,
        ForeignKey("public.questions.ques_id"),
        nullable=False
    )

    selected_answer = Column(Text, nullable=True)

    is_correct = Column(
        Boolean,
        nullable=False,
        default=False
    )
    
