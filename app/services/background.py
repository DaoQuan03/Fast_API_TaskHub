import logging
from typing import Any

logger = logging.getLogger(__name__)

notification_logs: list[dict[str, Any]] = []


def clear_notification_logs() -> None:
    notification_logs.clear()


def send_welcome_email(email: str, full_name: str) -> None:
    event = {
        "event": "welcome_email",
        "email": email,
        "full_name": full_name,
    }
    notification_logs.append(event)
    logger.info("Sent welcome email to %s (%s)", email, full_name)


def notify_task_assigned(task_id: int, title: str, assignee_id: int) -> None:
    event = {
        "event": "task_assigned",
        "task_id": task_id,
        "title": title,
        "assignee_id": assignee_id,
    }
    notification_logs.append(event)
    logger.info(
        "Notified user %s about assigned task %s (%s)",
        assignee_id,
        task_id,
        title,
    )


def notify_comment_added(task_id: int, comment_id: int, author_id: int) -> None:
    event = {
        "event": "comment_added",
        "task_id": task_id,
        "comment_id": comment_id,
        "author_id": author_id,
    }
    notification_logs.append(event)
    logger.info(
        "Notified about comment %s added to task %s by user %s",
        comment_id,
        task_id,
        author_id,
    )
