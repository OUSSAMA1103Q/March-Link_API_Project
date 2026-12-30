from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from auth_utils import get_current_user
from db import db
from models.notification import Notification

notifications_bp = Blueprint("notifications", __name__)


def _current_user_or_error():
    user = get_current_user()
    if not user:
        return None, (jsonify({"message": "User not found"}), 404)
    if not user.is_active:
        return None, (jsonify({"message": "Account is disabled"}), 403)
    return user, None


@notifications_bp.route("", methods=["GET"])
@jwt_required()
def list_my_notifications():
    """
    List notifications of the current user
    ---
    tags:
      - Notifications
    security:
      - Bearer: []
    description: >
      Returns only the authenticated user's notifications.
      Notifications are created when an admin approves, rejects, schedules,
      starts, or completes that user's logistics request, and when the owner
      cancels a submitted request. This MVP does not send email or push alerts.
    responses:
      200:
        description: Current user's notifications, newest first
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
      404:
        description: User not found
    """
    user, error = _current_user_or_error()
    if error:
        return error

    items = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .all()
    )
    return jsonify({
        "count": len(items),
        "notifications": [item.to_dict() for item in items],
    }), 200


@notifications_bp.route("/<int:notification_id>/read", methods=["POST"])
@jwt_required()
def mark_notification_read(notification_id):
    """
    Mark one of the current user's notifications as read
    ---
    tags:
      - Notifications
    security:
      - Bearer: []
    parameters:
      - in: path
        name: notification_id
        type: integer
        required: true
    description: >
      Users can mark only their own notifications as read.
      Marking an already-read notification succeeds and leaves it read.
      Another user's notification is treated as not found.
    responses:
      200:
        description: Notification marked as read
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
      404:
        description: Notification not found, or it belongs to another user
    """
    user, error = _current_user_or_error()
    if error:
        return error

    notification = Notification.query.get(notification_id)
    if not notification or notification.user_id != user.id:
        return jsonify({"message": "Notification not found"}), 404

    notification.is_read = True
    db.session.commit()

    return jsonify({
        "message": "Notification marked as read",
        "notification": notification.to_dict(),
    }), 200
