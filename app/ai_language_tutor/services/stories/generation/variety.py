import random
from typing import Literal, get_args


StoryGenre = Literal[
    "everyday_dialogue",
    "adventure",
    "fantasy",
    "sci_fi",
    "detective",
    "mystery",
    "horror",
    "romance",
    "comedy",
    "historical",
    "travel",
    "slice_of_life",
    "fable",
    "drama",
    "thriller",
    "custom",
]

GENRE_IDS: tuple[str, ...] = get_args(StoryGenre)

GENRE_PROMPTS: dict[str, str] = {
    "everyday_dialogue": "a realistic everyday dialogue between people, driven by a concrete situation",
    "adventure": "an adventure with a journey, risk and discovery",
    "fantasy": "a fantasy with an invented world or magic",
    "sci_fi": "a science-fiction story with a speculative technology or future setting",
    "detective": "a detective story with a puzzle that is solved by evidence",
    "mystery": "a mystery with an unexplained event and a gradual revelation",
    "horror": "a horror story with mounting dread and a frightening threat",
    "romance": "a romance with emotional tension and a meaningful connection",
    "comedy": "a comedy with humorous misunderstandings and a light resolution",
    "historical": "historical fiction set in a specific past era",
    "travel": "a travel story about a journey to an unfamiliar place",
    "slice_of_life": "a slice-of-life story about ordinary people and a small but meaningful change",
    "fable": "a fable with a simple lesson embodied in the plot, not stated as a moral",
    "drama": "a drama with emotional conflict and a serious choice",
    "thriller": "a thriller with escalating danger and suspense",
}

RANDOM_GENRES: tuple[str, ...] = tuple(genre for genre in GENRE_IDS if genre != "custom")

PLACES: tuple[str, ...] = (
    "a quiet coastal town",
    "a busy modern city",
    "an old mountain village",
    "a spaceship far from Earth",
    "a university campus",
    "a small family restaurant",
    "a remote island",
    "a snowy northern town",
    "a bustling train station",
    "a peaceful countryside farm",
)

TONES: tuple[str, ...] = (
    "warm and hopeful",
    "suspenseful",
    "humorous",
    "melancholic",
    "uplifting",
    "thoughtful",
    "light-hearted",
    "dramatic",
)


def pick_variety() -> tuple[str, str, str]:
    return (
        random.choice(RANDOM_GENRES),  # noqa: S311
        random.choice(PLACES),  # noqa: S311
        random.choice(TONES),  # noqa: S311
    )
