from db import db
from models.notification import Notification


def notify_request_owner(logistics_request, message):
    """Create an unread in-app notification for the request owner.

    Assumption: notifications are stored in the API only. Email and push are out of scope.
    """
    notification = Notification(
        user_id=logistics_request.user_id,
        request_id=logistics_request.id,
        message=message,
        is_read=False,
    )
    db.session.add(notification)
    return notification
