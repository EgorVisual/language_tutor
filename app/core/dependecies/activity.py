from ai_language_tutor.services.activity.service import ActivityLogService


def get_activity_log_service() -> ActivityLogService:
    return ActivityLogService()
