from fastapi import APIRouter

from api.v1.routes import (
    auth,
    cards,
    decks,
    stories,
    activity,
    settings,
    exercises,
    languages,
    statistics,
    transcriber,
    gamification,
    conversations,
    story_presets,
    language_tutor,
)


router = APIRouter(tags=["v1"], prefix="/v1")
router.include_router(auth.router, prefix="/auth")
router.include_router(settings.router)
router.include_router(languages.router)
router.include_router(language_tutor.router)
router.include_router(transcriber.router)
router.include_router(conversations.router)
router.include_router(cards.router)
router.include_router(decks.router)
router.include_router(exercises.router)
router.include_router(stories.router)
router.include_router(story_presets.router)
router.include_router(gamification.router)
router.include_router(activity.router)
router.include_router(statistics.router)
