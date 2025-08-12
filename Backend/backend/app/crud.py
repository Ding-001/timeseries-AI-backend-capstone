import uuid
from typing import Any, List, Dict
from decimal import Decimal
from datetime import datetime
import logging

from sqlmodel import Session, select
from sqlalchemy import text

from app.core.security import get_password_hash, verify_password
from app.models import Item, ItemCreate, User, UserCreate, UserUpdate, IAQFact, IAQFactCreate, ChatHistory, UploadedFile

# configure logger
logger = logging.getLogger(__name__)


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
    """Create a single IAQFact record"""
    db_iaq_fact = IAQFact.model_validate(iaq_fact_in)
    session.add(db_iaq_fact)
    session.commit()
    session.refresh(db_iaq_fact)
    return db_iaq_fact


def create_iaq_facts_batch(*, session: Session, iaq_facts: List[IAQFactCreate]) -> dict:
    """Batch create IAQFact records, simple batch insert, skip entire batch on conflict"""
    inserted_count = 0
    error_count = 0

    try:
        # convert to database model objects
        db_objects = []
        for fact in iaq_facts:
            try:
                fact_dict = fact.model_dump()
                fact_dict['id'] = None  # let database auto-generate ID
                db_obj = IAQFact(**fact_dict)
                db_objects.append(db_obj)
            except Exception as e:
                logger.error(f"Failed to convert single record: {e}")
                error_count += 1
                continue

        if db_objects:
            # batch insert
            session.add_all(db_objects)
            session.commit()
            inserted_count = len(db_objects)
            logger.info(f"Batch insert successful: {inserted_count} records")

    except Exception as e:
        session.rollback()
        # check if it's a unique constraint conflict
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            logger.warning("Duplicate data detected, skipping entire batch")
            inserted_count = 0
            error_count = len(iaq_facts)
        else:
            logger.error(f"Batch insert failed: {e}")
            inserted_count = 0
            error_count = len(iaq_facts)

    return {
        "inserted": inserted_count,
        "errors": error_count
    }


def get_iaq_facts_by_space(*, session: Session, space: str, limit: int = 100) -> List[IAQFact]:
    """Get IAQFact records by space"""
    statement = select(IAQFact).where(IAQFact.space == space).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_by_metric(*, session: Session, metric: str, limit: int = 100) -> List[IAQFact]:
    """Get IAQFact records by metric type"""
    statement = select(IAQFact).where(IAQFact.metric == metric).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_by_time_range(*, session: Session, start_time: str, end_time: str, limit: int = 100) -> List[IAQFact]:
    """Get IAQFact records by time range"""
    statement = select(IAQFact).where(
        IAQFact.ts >= start_time,
        IAQFact.ts <= end_time
    ).limit(limit)
    return session.exec(statement).all()


# V2 version CRUD operations - high-performance batch insert
def create_iaq_facts_v2_batch(*, session: Session, iaq_facts: List) -> Dict[str, int]:
    """Optimized high-performance batch create IAQFactV2 records"""
    from app.models import IAQFactV2, IAQFactV2Create
    from sqlalchemy.dialects.postgresql import insert
    from sqlalchemy.exc import IntegrityError
    import traceback

    if not iaq_facts:
        return {"inserted": 0, "errors": 0}

    error_count = 0

    try:
        # preprocess data: convert to dictionary list
        data_dicts = []
        current_time = datetime.utcnow()

        for iaq_fact_data in iaq_facts:
            try:
                # ensure correct serialization method
                if hasattr(iaq_fact_data, 'model_dump'):
                    data_dict = iaq_fact_data.model_dump()
                elif hasattr(iaq_fact_data, 'dict'):
                    data_dict = iaq_fact_data.dict()
                else:
                    logger.error(f"Cannot serialize data object: {type(iaq_fact_data)}")
                    error_count += 1
                    continue

                # ensure time fields exist
                if 'created_at' not in data_dict or data_dict['created_at'] is None:
                    data_dict['created_at'] = current_time
                if 'updated_at' not in data_dict or data_dict['updated_at'] is None:
                    data_dict['updated_at'] = current_time

                # validate required fields
                required_fields = ['timeslot',
                                   'space_identifier', 'metric', 'value']
                if all(field in data_dict and data_dict[field] is not None for field in required_fields):
                    data_dicts.append(data_dict)
                else:
                    logger.error(f"Record missing required fields: {data_dict}")
                    error_count += 1

            except Exception as e:
                logger.error(f"Data conversion error: {e}")
                error_count += 1
                continue

        if not data_dicts:
            return {"inserted": 0, "errors": error_count}

        # use PostgreSQL efficient UPSERT operation
        stmt = insert(IAQFactV2.__table__).values(data_dicts)

        # update record on unique constraint conflict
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

        # execute batch insert - don't commit transaction here, let outer layer control
        result = session.execute(upsert_stmt)

        # return successfully inserted record count
        inserted_count = len(data_dicts)

        return {
            "inserted": inserted_count,
            "errors": error_count
        }

    except IntegrityError as e:
        session.rollback()
        logger.error(f"Data integrity error: {e}")
        logger.info("Attempting to use fallback solution...")
        return _fallback_insert_v2(session=session, iaq_facts=iaq_facts)

    except Exception as e:
        session.rollback()
        logger.error(f"Batch insert failed: {e}")
        logger.debug(f"Error details: {traceback.format_exc()}")
        logger.info("Attempting to use fallback solution...")
        return _fallback_insert_v2(session=session, iaq_facts=iaq_facts)


def _fallback_insert_v2(*, session: Session, iaq_facts: List) -> Dict[str, int]:
    """Simplified fallback solution: insert one by one"""
    from app.models import IAQFactV2

    inserted_count = 0
    error_count = 0
    current_time = datetime.utcnow()

    logger.info(f"Using fallback solution to process {len(iaq_facts)} records...")

    for i, iaq_fact_data in enumerate(iaq_facts):
        try:
            # directly create new record, rely on database unique constraint to handle duplicates
            if hasattr(iaq_fact_data, 'model_dump'):
                data_dict = iaq_fact_data.model_dump()
            else:
                data_dict = iaq_fact_data.dict()

            # ensure time fields
            if 'created_at' not in data_dict:
                data_dict['created_at'] = current_time
            if 'updated_at' not in data_dict:
                data_dict['updated_at'] = current_time

            db_obj = IAQFactV2(**data_dict)
            session.add(db_obj)

            # commit every 100 records to reduce memory usage
            if (i + 1) % 100 == 0:
                try:
                    session.commit()
                    inserted_count += 100
                    logger.info(f"Fallback solution: processed {i + 1} records")
                except Exception as e:
                    session.rollback()
                    error_count += 100
                    logger.error(f"Commit failed: {e}")

        except Exception as e:
            error_count += 1
            if error_count <= 5:  # only print first 5 errors
                logger.error(f"Individual insert error: {e}")
            continue

    # process remaining records
    remaining = len(iaq_facts) % 100
    if remaining > 0:
        try:
            session.commit()
            inserted_count += remaining
        except Exception as e:
            session.rollback()
            error_count += remaining
            logger.error(f"Final commit failed: {e}")

    logger.info(f"Fallback solution completed: success {inserted_count}, failed {error_count}")
    return {"inserted": inserted_count, "errors": error_count}


def get_iaq_facts_v2_by_space(*, session: Session, space: str, limit: int = 100) -> List:
    """Get IAQFactV2 records by space identifier"""
    from app.models import IAQFactV2
    statement = select(IAQFactV2).where(
        IAQFactV2.space_identifier == space).limit(limit)
    return session.exec(statement).all()


def get_iaq_facts_v2_by_metric(*, session: Session, metric: str, limit: int = 100) -> List:
    """Get IAQFactV2 records by metric type"""
    from app.models import IAQFactV2
    statement = select(IAQFactV2).where(
        IAQFactV2.metric == metric).limit(limit)
    return session.exec(statement).all()


# ChatHistory related CRUD operations
def create_chat_history(*, session: Session, user_id: uuid.UUID, question: str, answer: str, short_answer: str = None) -> ChatHistory:
    db_obj = ChatHistory(user_id=user_id, question=question,
                         answer=answer, short_answer=short_answer)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def get_chat_history_by_user(*, session: Session, user_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[ChatHistory]:
    statement = select(ChatHistory).where(ChatHistory.user_id == user_id).order_by(
        ChatHistory.created_at.desc()).offset(skip).limit(limit)
    return session.exec(statement).all()


def delete_chat_history_by_id(*, session: Session, chat_history_id: int) -> None:
    obj = session.get(ChatHistory, chat_history_id)
    if obj:
        session.delete(obj)
        session.commit()


def get_uploaded_file_by_hash(session, file_hash: str) -> UploadedFile | None:
    """Find uploaded file by file hash"""
    statement = select(UploadedFile).where(UploadedFile.file_hash == file_hash)
    return session.exec(statement).first()


def create_uploaded_file(session, filename: str, file_hash: str) -> UploadedFile:
    """Insert new uploaded file metadata"""
    uploaded_file = UploadedFile(filename=filename, file_hash=file_hash)
    session.add(uploaded_file)
    session.commit()
    session.refresh(uploaded_file)
    return uploaded_file
