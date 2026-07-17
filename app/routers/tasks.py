import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, BackgroundTasks
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(prefix="/tasks", tags=["Tasks"])

# Per-route rate limiting. Keyed by client IP - swap get_remote_address for a
# per-user key (e.g. user id from the JWT) if you want per-account limits instead.
limiter = Limiter(key_func=get_remote_address)


def send_task_notification(task_title: str, owner_email: str):
    """
    Stand-in for a real notification (email/SMS/push). Runs AFTER the response
    is sent back to the client, so the API stays fast even if this is slow.
    Swap this for a Celery task + Redis broker if you need it to survive a
    server restart or run on a separate worker process.
    """
    time.sleep(1)  # simulate network latency to a mail provider
    print(f"[notification] '{task_title}' created — confirmation queued for {owner_email}")


@router.post("/", response_model=schemas.TaskOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def create_task(
    request: Request,
    task_in: schemas.TaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    task = models.Task(**task_in.model_dump(), owner_id=current_user.id)
    db.add(task)
    db.commit()
    db.refresh(task)

    background_tasks.add_task(send_task_notification, task.title, current_user.email)
    return task


@router.get("/", response_model=schemas.PaginatedTasks)
def list_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    status_filter: Optional[models.TaskStatus] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    query = db.query(models.Task).filter(models.Task.owner_id == current_user.id)

    if status_filter:
        query = query.filter(models.Task.status == status_filter)

    total = query.count()
    items = (
        query.order_by(models.Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/{task_id}", response_model=schemas.TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(db, task_id, current_user.id)
    return task


@router.patch("/{task_id}", response_model=schemas.TaskOut)
def update_task(
    task_id: int,
    task_in: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(db, task_id, current_user.id)
    for field, value in task_in.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(db, task_id, current_user.id)
    db.delete(task)
    db.commit()
    return None


def _get_owned_task_or_404(db: Session, task_id: int, owner_id: int) -> models.Task:
    task = (
        db.query(models.Task)
        .filter(models.Task.id == task_id, models.Task.owner_id == owner_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
