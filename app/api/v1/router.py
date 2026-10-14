from fastapi import APIRouter

from api.v1.routes import cards, decks, stories, transcriber, conversations, language_tutor


router = APIRouter(tags=["v1"], prefix="/v1")
router.include_router(language_tutor.router)
router.include_router(transcriber.router)
router.include_router(conversations.router)
router.include_router(cards.router)
router.include_router(decks.router)
router.include_router(stories.router)

