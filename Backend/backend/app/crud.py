import uuid
from typing import Any, List, Dict
from decimal import Decimal
from datetime import datetime

from sqlmodel import Session, select
from sqlalchemy import text

from app.core.security import get_password_hash, verify_password
from app.models import Item, ItemCreate, User, UserCreate, UserUpdate, IAQFact, IAQFactCreate, ChatHistory, UploadedFile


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


# V2版本的CRUD操作 - 高性能批量插入
def create_iaq_facts_v2_batch(*, session: Session, iaq_facts: List) -> Dict[str, int]:
    """优化的高性能批量创建IAQFactV2记录"""
    from app.models import IAQFactV2, IAQFactV2Create
    from sqlalchemy.dialects.postgresql import insert
    from sqlalchemy.exc import IntegrityError
    import traceback
    
    if not iaq_facts:
        return {"inserted": 0, "errors": 0}
    
    error_count = 0
    
    try:
        # 预处理数据：转换为字典列表
        data_dicts = []
        current_time = datetime.utcnow()
        
        for iaq_fact_data in iaq_facts:
            try:
                # 确保使用正确的序列化方法
                if hasattr(iaq_fact_data, 'model_dump'):
                    data_dict = iaq_fact_data.model_dump()
                elif hasattr(iaq_fact_data, 'dict'):
                    data_dict = iaq_fact_data.dict()
                else:
                    print(f"无法序列化数据对象: {type(iaq_fact_data)}")
                    error_count += 1
                    continue
                
                # 确保时间字段存在
                if 'created_at' not in data_dict or data_dict['created_at'] is None:
                    data_dict['created_at'] = current_time
                if 'updated_at' not in data_dict or data_dict['updated_at'] is None:
                    data_dict['updated_at'] = current_time
                    
                # 验证必要字段
                required_fields = ['timeslot', 'space_identifier', 'metric', 'value']
                if all(field in data_dict and data_dict[field] is not None for field in required_fields):
                    data_dicts.append(data_dict)
                else:
                    print(f"缺少必要字段的记录: {data_dict}")
                    error_count += 1
                    
            except Exception as e:
                print(f"数据转换错误: {e}")
                error_count += 1
                continue
        
        if not data_dicts:
            return {"inserted": 0, "errors": error_count}
        
        # 使用PostgreSQL的高效UPSERT操作
        stmt = insert(IAQFactV2.__table__).values(data_dicts)
        
        # 在唯一约束冲突时更新记录
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=['timeslot', 'space_identifier', 'metric'],
            set_={
                'value': stmt.excluded.value,
                'level': stmt.excluded.level,
                'building_identifier': stmt.excluded.building_identifier,
                'source': stmt.excluded.source,
                'updated_at': current_time
            }
        )
        
        # 执行批量插入 - 不在这里提交事务，让外层控制
        result = session.execute(upsert_stmt)
        
        # 返回成功插入的记录数
        inserted_count = len(data_dicts)
        
        return {
            "inserted": inserted_count, 
            "errors": error_count
        }
        
    except IntegrityError as e:
        session.rollback()
        print(f"数据完整性错误: {e}")
        print(f"尝试使用回退方案...")
        return _fallback_insert_v2(session=session, iaq_facts=iaq_facts)
        
    except Exception as e:
        session.rollback()
        print(f"批量插入失败: {e}")
        print(f"错误详情: {traceback.format_exc()}")
        print(f"尝试使用回退方案...")
        return _fallback_insert_v2(session=session, iaq_facts=iaq_facts)


def _fallback_insert_v2(*, session: Session, iaq_facts: List) -> Dict[str, int]:
    """简化的回退方案：逐条插入"""
    from app.models import IAQFactV2
    
    inserted_count = 0
    error_count = 0
    current_time = datetime.utcnow()
    
    print(f"使用回退方案处理 {len(iaq_facts)} 条记录...")
    
    for i, iaq_fact_data in enumerate(iaq_facts):
        try:
            # 直接创建新记录，依赖数据库的唯一约束处理重复
            if hasattr(iaq_fact_data, 'model_dump'):
                data_dict = iaq_fact_data.model_dump()
            else:
                data_dict = iaq_fact_data.dict()
            
            # 确保时间字段
            if 'created_at' not in data_dict:
                data_dict['created_at'] = current_time
            if 'updated_at' not in data_dict:
                data_dict['updated_at'] = current_time
            
            db_obj = IAQFactV2(**data_dict)
            session.add(db_obj)
            
            # 每100条记录提交一次，减少内存占用
            if (i + 1) % 100 == 0:
                try:
                    session.commit()
                    inserted_count += 100
                    print(f"回退方案：已处理 {i + 1} 条记录")
                except Exception as e:
                    session.rollback()
                    error_count += 100
                    print(f"提交失败: {e}")
            
        except Exception as e:
            error_count += 1
            if error_count <= 5:  # 只打印前5个错误
                print(f"逐条插入错误: {e}")
            continue
    
    # 处理剩余记录
    remaining = len(iaq_facts) % 100
    if remaining > 0:
        try:
            session.commit()
            inserted_count += remaining
        except Exception as e:
            session.rollback()
            error_count += remaining
            print(f"最终提交失败: {e}")
    
    print(f"回退方案完成：成功 {inserted_count}，失败 {error_count}")
    return {"inserted": inserted_count, "errors": error_count}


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


def get_uploaded_file_by_hash(session, file_hash: str) -> UploadedFile | None:
    """根据文件哈希查找已上传文件"""
    statement = select(UploadedFile).where(UploadedFile.file_hash == file_hash)
    return session.exec(statement).first()


def create_uploaded_file(session, filename: str, file_hash: str) -> UploadedFile:
    """插入新上传文件元数据"""
    uploaded_file = UploadedFile(filename=filename, file_hash=file_hash)
    session.add(uploaded_file)
    session.commit()
    session.refresh(uploaded_file)
    return uploaded_file
