from http import HTTPStatus

from fastapi import APIRouter, HTTPException
from ai_language_tutor.languages.registry import (
    get_language,
    list_languages,
    language_public_dict,
    get_default_support_language,
    get_default_learning_language,
)

from api.v1.scheme.languages import LanguageItem, LanguageUiResponse, LanguageListResponse


router = APIRouter()


@router.get("/languages/", status_code=HTTPStatus.OK)
async def list_available_languages() -> LanguageListResponse:
    return LanguageListResponse(
        languages=[LanguageItem(**language_public_dict(pack)) for pack in list_languages()],
        default_learning_language=get_default_learning_language(),
        default_support_language=get_default_support_language(),
    )


@router.get("/languages/{code}/ui/", status_code=HTTPStatus.OK)
async def get_language_ui(code: str) -> LanguageUiResponse:
    pack = get_language(code)
    if pack is None:
        raise HTTPException(status_code=404, detail="Language not found")
    return LanguageUiResponse(code=pack.code, strings=pack.ui_strings, plurals=pack.ui_plurals)
