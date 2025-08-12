import uuid
from typing import Any, Optional, List
from fastapi import APIRouter, HTTPException, Query
from sqlmodel import Session
from pydantic import BaseModel, Field
from datetime import datetime
from app.api.deps import SessionDep, CurrentUser
from app.models import ChatHistory
from app import crud
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["history"])


# response models
class ChatHistoryResponse(BaseModel):
    id: int
    question: str
    answer: str
    short_answer: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatHistoryListResponse(BaseModel):
    items: List[ChatHistoryResponse]
    total: int
    page: int
    size: int
    total_pages: int


class DeleteResponse(BaseModel):
    message: str
    deleted_count: int


@router.post("/", response_model=ChatHistory)
def create_chat_history(question: str, answer: str, session: SessionDep, current_user: CurrentUser) -> Any:
    return crud.create_chat_history(session=session, user_id=current_user.id, question=question, answer=answer)


@router.get("/", response_model=ChatHistoryListResponse)
def get_chat_history(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    size: int = Query(20, ge=1, le=100,
                      description="Items per page, maximum 100"),
    search: Optional[str] = Query(
        None, description="Search keyword, search in questions and answers")
) -> Any:
    """
    Get user's chat history records
    - **page**: Page number, starting from 1
    - **size**: Items per page, maximum 100
    - **search**: Optional search keyword
    """
    try:
        skip = (page - 1) * size

        # get history records
        history_list = crud.get_chat_history_by_user(
            session=session,
            user_id=current_user.id,
            skip=skip,
            limit=size
        )

        # if search keyword exists, filter results
        if search:
            search_lower = search.lower()
            history_list = [
                h for h in history_list
                if search_lower in h.question.lower() or search_lower in h.answer.lower()
            ]

        # get total count (simplified version, should be done at SQL level in practice)
        all_history = crud.get_chat_history_by_user(
            session=session,
            user_id=current_user.id,
            skip=0,
            limit=1000  # limit maximum query count
        )

        if search:
            search_lower = search.lower()
            total = len([
                h for h in all_history
                if search_lower in h.question.lower() or search_lower in h.answer.lower()
            ])
        else:
            total = len(all_history)

        total_pages = (total + size - 1) // size

        return ChatHistoryListResponse(
            items=[ChatHistoryResponse.model_validate(
                h) for h in history_list],
            total=total,
            page=page,
            size=size,
            total_pages=total_pages
        )

    except Exception as e:
        logger.error(f"Get chat history failed: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Failed to retrieve chat history")


class BatchDeleteRequest(BaseModel):
    history_ids: List[int] = Field(...,
                                   description="List of chat history IDs to delete")


@router.delete("/batch", response_model=DeleteResponse)
def batch_delete_chat_history(
    request: BatchDeleteRequest,
    session: SessionDep,
    current_user: CurrentUser
) -> Any:
    """
    Batch delete chat history records
    """
    try:
        if not request.history_ids:
            raise HTTPException(
                status_code=400, detail="No history IDs provided")

        deleted_count = 0
        not_found_ids = []

        for history_id in request.history_ids:
            obj = session.get(ChatHistory, history_id)
            if obj and obj.user_id == current_user.id:
                crud.delete_chat_history_by_id(
                    session=session,
                    chat_history_id=history_id
                )
                deleted_count += 1
            else:
                not_found_ids.append(history_id)

        logger.info(
            f"User {current_user.id} batch deleted {deleted_count} chat histories")

        message = f"Successfully deleted {deleted_count} chat history records"
        if not_found_ids:
            message += f". {len(not_found_ids)} records not found or no permission: {not_found_ids}"

        return DeleteResponse(
            message=message,
            deleted_count=deleted_count
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch delete chat history failed: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Failed to batch delete chat history")


@router.delete("/clear-all", response_model=DeleteResponse)
def clear_all_chat_history(
    session: SessionDep,
    current_user: CurrentUser,
    confirm: bool = Query(...,
                          description="Confirm to clear all history records, must be true")
) -> Any:
    """
    Clear all chat history records for the user
    - **confirm**: Must be true to execute the clear operation
    """
    try:
        if not confirm:
            raise HTTPException(
                status_code=400,
                detail="Must confirm with confirm=true to clear all history"
            )

        # get all history records
        all_history = crud.get_chat_history_by_user(
            session=session,
            user_id=current_user.id,
            skip=0,
            limit=10000  # assume user won't exceed 10000 records
        )

        deleted_count = 0
        for history in all_history:
            crud.delete_chat_history_by_id(
                session=session,
                chat_history_id=history.id
            )
            deleted_count += 1

        logger.warning(
            f"User {current_user.id} cleared all chat history ({deleted_count} records)")

        return DeleteResponse(
            message=f"Successfully cleared all chat history. {deleted_count} records deleted.",
            deleted_count=deleted_count
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Clear all chat history failed: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Failed to clear all chat history")


@router.delete("/{chat_history_id}", response_model=DeleteResponse)
def delete_chat_history(
    chat_history_id: int,
    session: SessionDep,
    current_user: CurrentUser
) -> Any:
    """
    Delete a single chat history record
    """
    try:
        obj = session.get(ChatHistory, chat_history_id)
        if not obj or obj.user_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Chat history not found or no permission"
            )

        crud.delete_chat_history_by_id(
            session=session,
            chat_history_id=chat_history_id
        )

        logger.info(
            f"User {current_user.id} deleted chat history {chat_history_id}")

        return DeleteResponse(
            message="Chat history deleted successfully",
            deleted_count=1
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete chat history failed: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Failed to delete chat history")
