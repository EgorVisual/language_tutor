def again_percent(review_count: int, lapses: int) -> int | None:
    if review_count <= 0:
        return None
    return round(lapses / review_count * 100)
