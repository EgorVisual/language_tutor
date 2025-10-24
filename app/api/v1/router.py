from fastapi import APIRouter

from api.v1.routes import language_tutor, transcriber


router = APIRouter(tags=["v1"], prefix="/v1")
router.include_router(language_tutor.router)
router.include_router(transcriber.router)

