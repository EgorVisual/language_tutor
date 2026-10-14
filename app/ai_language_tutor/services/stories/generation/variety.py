import random


GENRES: tuple[str, ...] = (
    "mystery",
    "adventure",
    "science fiction",
    "slice of life",
    "historical fiction",
    "comedy",
    "travel story",
    "detective story",
    "fantasy",
    "coming-of-age",
)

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
        random.choice(GENRES),  # noqa: S311
        random.choice(PLACES),  # noqa: S311
        random.choice(TONES),  # noqa: S311
    )
