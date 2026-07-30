from fastapi import APIRouter

from api.v1.routes import transcriber, conversations, language_tutor


router = APIRouter(tags=["v1"], prefix="/v1")
router.include_router(language_tutor.router)
router.include_router(transcriber.router)
router.include_router(conversations.router)

