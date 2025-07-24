import uuid
from typing import Any, List, Dict
from decimal import Decimal
from datetime import datetime

from sqlmodel import Session, select
from sqlalchemy import text

from app.core.security import get_password_hash, verify_password
from app.models import Item, ItemCreate, User, UserCreate, UserUpdate, IAQFact, IAQFactCreate, ChatHistory


def create_user(*, session: Session, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create, update={
            "hashed_password": get_password_hash(user_create.password)}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> Any:
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        return None
    if not verify_password(password, db_user.hashed_password):
        return None
    return db_user


def create_item(*, session: Session, item_in: ItemCreate, owner_id: uuid.UUID) -> Item:
    db_item = Item.model_validate(item_in, update={"owner_id": owner_id})
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


def create_iaq_fact(*, session: Session, iaq_fact_in: IAQFactCreate) -> IAQFact:
    """创建单个IAQFact记录"""
    db_iaq_fact = IAQFact.model_validate(iaq_fact_in)
    session.add(db_iaq_fact)
    session.commit()
    session.refresh(db_iaq_fact)
    return db_iaq_fact


def create_iaq_facts_batch(*, session: Session, iaq_facts: List[IAQFactCreate]) -> dict:
    """批量创建IAQFact记录，简单批量插入，遇到冲突就跳过整个批次"""
    inserted_count = 0
    error_count = 0

    try:
        # 转换为数据库模型对象
        db_objects = []
        for fact in iaq_facts:
            try:
                fact_dict = fact.model_dump()
                fact_dict['id'] = None  # 让数据库自动生成ID
                db_obj = IAQFact(**fact_dict)
                db_objects.append(db_obj)
            except Exception as e:
                print(f"转换单个记录失败")
                error_count += 1
                continue

        if db_objects:
            # 批量插入
            session.add_all(db_objects)
            session.commit()
            inserted_count = len(db_objects)
            print(f"批量插入成功: {inserted_count} 条记录")

    except Exception as e:
        session.rollback()
        # 检查是否是唯一约束冲突
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            print("检测到重复数据，跳过整个批次")
            inserted_count = 0
            error_count = len(iaq_facts)
        else:
            print(f"批量插入失败...")
            inserted_count = 0
            error_count = len(iaq_facts)

    return {
        "inserted": inserted_count,
        "errors": error_count
    }


def get_iaq_facts_by_space(*, session: Session, space: str, limit: int = 100) -> List[IAQFact]:
    """根据空间获取IAQFact记录"""
    statement = select(IAQFact).where(IAQFact.space == space).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_by_metric(*, session: Session, metric: str, limit: int = 100) -> List[IAQFact]:
    """根据指标类型获取IAQFact记录"""
    statement = select(IAQFact).where(IAQFact.metric == metric).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_by_time_range(*, session: Session, start_time: str, end_time: str, limit: int = 100) -> List[IAQFact]:
    """根据时间范围获取IAQFact记录"""
    statement = select(IAQFact).where(
        IAQFact.ts >= start_time,
        IAQFact.ts <= end_time
    ).limit(limit)
    return session.exec(statement).all()


# V2版本的CRUD操作
def create_iaq_facts_v2_batch(*, session: Session, iaq_facts: List) -> Dict[str, int]:
    """批量创建IAQFactV2记录"""
    from app.models import IAQFactV2, IAQFactV2Create
    
    inserted_count = 0
    error_count = 0
    
    for iaq_fact_data in iaq_facts:
        try:
            # 检查是否已存在相同的记录
            existing = session.exec(
                select(IAQFactV2).where(
                    IAQFactV2.timeslot == iaq_fact_data.timeslot,
                    IAQFactV2.space_identifier == iaq_fact_data.space_identifier,
                    IAQFactV2.metric == iaq_fact_data.metric
                )
            ).first()
            
            if existing:
                # 更新现有记录
                existing.value = iaq_fact_data.value
                existing.level = iaq_fact_data.level
                existing.building_identifier = iaq_fact_data.building_identifier
                existing.updated_at = datetime.utcnow()
                session.add(existing)
            else:
                # 创建新记录
                db_obj = IAQFactV2.model_validate(iaq_fact_data)
                session.add(db_obj)
            
            inserted_count += 1
            
        except Exception as e:
            print(f"Error inserting IAQFactV2: {e}")
            error_count += 1
            continue
    
    try:
        session.commit()
        return {"inserted": inserted_count, "errors": error_count}
    except Exception as e:
        session.rollback()
        print(f"Error committing batch: {e}")
        return {"inserted": 0, "errors": len(iaq_facts)}


def get_iaq_facts_v2_by_space(*, session: Session, space: str, limit: int = 100) -> List:
    """根据空间标识符获取IAQFactV2记录"""
    from app.models import IAQFactV2
    statement = select(IAQFactV2).where(IAQFactV2.space_identifier == space).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_v2_by_metric(*, session: Session, metric: str, limit: int = 100) -> List:
    """根据指标类型获取IAQFactV2记录"""
    from app.models import IAQFactV2
    statement = select(IAQFactV2).where(IAQFactV2.metric == metric).limit(limit)
    return session.exec(statement).all()


# ChatHistory相关的CRUD操作
def create_chat_history(*, session: Session, user_id: uuid.UUID, question: str, answer: str, short_answer: str = None) -> ChatHistory:
    db_obj = ChatHistory(user_id=user_id, question=question, answer=answer, short_answer=short_answer)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_chat_history_by_user(*, session: Session, user_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[ChatHistory]:
    statement = select(ChatHistory).where(ChatHistory.user_id == user_id).order_by(ChatHistory.created_at.desc()).offset(skip).limit(limit)
    return session.exec(statement).all()


def delete_chat_history_by_id(*, session: Session, chat_history_id: int) -> None:
    obj = session.get(ChatHistory, chat_history_id)
    if obj:
        session.delete(obj)
        session.commit()
