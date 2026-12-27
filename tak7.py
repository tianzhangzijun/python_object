from __future__ import annotations

import hashlib
import secrets
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel,Field,field_validator

from fastapi import Depends, FastAPI, Header, HTTPException, status
from sqlalchemy import (
    Column, Integer, String, ForeignKey, Table, DateTime, create_engine,
)
from sqlalchemy.orm import (
    declarative_base, relationship, sessionmaker, Session,
)


DATABASE_URL = 'sqlite:///./todo.db'
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


todo_tag = Table(
    'todo_tag', Base.metadata,
    Column('todo_id', Integer, ForeignKey('todos.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True),
)


class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, index=True, nullable=False)
    salt = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)

    todos = relationship('Todo', back_populates='owner',
                         cascade='all, delete-orphan')


class Todo(Base):
    __tablename__ = 'todos'
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String, default='')
    done = Column(Integer, default=0)  # 0/1
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship('User', back_populates='todos')
    tags = relationship('Tag', secondary=todo_tag, back_populates='todos')


class Tag(Base):
    __tablename__ = 'tags'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    todos = relationship('Todo', secondary=todo_tag, back_populates='tags')


Base.metadata.create_all(bind=engine)



class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: str = ''
    tags: List[str] = []


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = None
    done: Optional[int] = Field(None, ge=0, le=1)
    tags: list = Field(default=None)


class TodoOut(BaseModel):
    id: int
    title: str
    description: str
    done: bool
    tags: List[str]

    class Config:
        from_attributes = True

    @field_validator('tags',mode='before')
    @classmethod
    def check_tags(cls, v):
        return [t.name if isinstance(t, Tag) else t for t in v]



class TodoRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, todo_id: int) -> Optional[Todo]:
        return self.db.get(Todo, todo_id)

    def list_by_user(self, user_id: int) -> List[Todo]:
        return (self.db.query(Todo)
                .filter(Todo.owner_id == user_id)
                .order_by(Todo.created_at.desc())
                .all())

    def add(self, todo: Todo) -> Todo:
        self.db.add(todo)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    def resolve_tags(self, names: List[str]) -> List[Tag]:
        tags = []
        for raw in names:
            name = raw.strip().lower()
            if not name:
                continue
            tag = self.db.query(Tag).filter(Tag.name == name).first()
            if tag is None:
                tag = Tag(name=name)
                self.db.add(tag)
                self.db.flush()
            tags.append(tag)
        return tags



_TOKENS: dict = {}


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        'sha256', password.encode(), salt.encode(), 100000).hex()


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, username: str, password: str) -> User:
        if self.db.query(User).filter(User.username == username).first():
            raise HTTPException(status.HTTP_409_CONFLICT, '用户名已存在')
        salt = secrets.token_hex(16)
        user = User(username=username, salt=salt,
                    password_hash=_hash(password, salt))
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def verify(self, username: str, password: str) -> str:
        user = self.db.query(User).filter(User.username == username).first()
        if not user or _hash(password, user.salt) != user.password_hash:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, '用户名或密码错误')
        token = secrets.token_hex(24)
        _TOKENS[token] = user.id
        return token


class TodoService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TodoRepository(db)

    def _owned_or_403(self, todo: Optional[Todo], user_id: int) -> Todo:
        if todo is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Todo 不存在')
        if todo.owner_id != user_id:
            # 关键安全点: 用户不能访问其他用户的数据
            raise HTTPException(status.HTTP_403_FORBIDDEN, '无权访问该资源')
        return todo

    def list(self, user_id: int) -> List[Todo]:
        return self.repo.list_by_user(user_id)

    def create(self, user_id: int, data: TodoCreate) -> Todo:
        todo = Todo(title=data.title, description=data.description,
                    owner_id=user_id)
        todo.tags = self.repo.resolve_tags(data.tags)
        return self.repo.add(todo)

    def update(self, user_id: int, todo_id: int, data: TodoUpdate) -> Todo:
        todo = self._owned_or_403(self.repo.get(todo_id), user_id)
        if data.title is not None:
            todo.title = data.title
        if data.description is not None:
            todo.description = data.description
        if data.done is not None:
            todo.done = data.done
        if data.tags is not None:
            todo.tags = self.repo.resolve_tags(data.tags)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    def delete(self, user_id: int, todo_id: int) -> None:
        todo = self._owned_or_403(self.repo.get(todo_id), user_id)
        self.db.delete(todo)
        self.db.commit()


app = FastAPI(title='FastAPI Todo API')


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def current_user(authorization: str = Header(None),
                 db: Session = Depends(get_db)) -> User:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='需要有效的登录凭证')
    token = authorization.removeprefix('Bearer ').strip()
    user_id = _TOKENS.get(token)
    if not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, '需要有效的登录凭证')
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, '用户不存在')
    return user


@app.post('/register')
def register(username: str, password: str, db: Session = Depends(get_db)):
    user = AuthService(db).register(username, password)
    return {'id': user.id, 'username': user.username}


@app.post('/login')
def login(username: str, password: str, db: Session = Depends(get_db)):
    token = AuthService(db).verify(username, password)
    return {'access_token': token, 'token_type': 'bearer'}


@app.get('/todos', response_model=List[TodoOut])
def list_todos(user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    return TodoService(db).list(user.id)


@app.post('/todos', response_model=TodoOut, status_code=status.HTTP_201_CREATED)
def create_todo(payload: TodoCreate, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    return TodoService(db).create(user.id, payload)


@app.patch('/todos/{todo_id}', response_model=TodoOut)
def update_todo(todo_id: int, payload: TodoUpdate,
                user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    return TodoService(db).update(user.id, todo_id, payload)


@app.delete('/todos/{todo_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    TodoService(db).delete(user.id, todo_id)



import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    return TestClient(app)


def _register_and_login(client, name):
    client.post('/register', params={'username': name, 'password': 'pw123456'})
    resp = client.post('/login', params={'username': name, 'password': 'pw123456'})
    return {'Authorization': 'Bearer ' + resp.json()['access_token']}


def test_requires_auth(client):
    assert client.get('/todos').status_code == 401


def test_create_list_tags(client):
    h = _register_and_login(client, 'alice')
    r = client.post('/todos', json={'title': '写周报', 'tags': ['Work']}, headers=h)
    assert r.status_code == 201
    assert r.json()['tags'] == ['work']


def test_user_isolation(client):
    ha = _register_and_login(client, 'bob')
    hb = _register_and_login(client, 'carol')
    todo_id = client.post('/todos', json={'title': '私密'}, headers=ha).json()['id']

    assert client.patch(f'/todos/{todo_id}', json={'done': 1},
                        headers=hb).status_code == 403

    assert client.delete('/todos/999999', headers=hb).status_code == 404
