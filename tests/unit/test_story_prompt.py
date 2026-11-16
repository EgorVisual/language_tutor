from ai_language_tutor.services.stories.generation.prompt import build_story_prompt
from ai_language_tutor.services.stories.generation.generator import StoryRequest


def make_request(**overrides: object) -> StoryRequest:
    values: dict[str, object] = {
        "level": 3,
        "size": "medium",
        "language": "en",
        "translation_language": "ru",
    }
    values.update(overrides)
    return StoryRequest(**values)


def test_level_five_uses_c1_grammar_and_long_sentences() -> None:
    prompt = build_story_prompt(make_request(level=5))

    assert "LEVEL PROFILE (level 5" in prompt
    assert "C1" in prompt
    assert "20-35 words" in prompt
    assert "inversion" in prompt
    assert "cleft sentences" in prompt


def test_level_one_uses_a1_grammar_and_short_sentences() -> None:
    prompt = build_story_prompt(make_request(level=1))

    assert "A1" in prompt
    assert "5-9 words" in prompt
    assert "present simple" in prompt
    assert "C1" not in prompt


def test_language_pack_levels_override_defaults() -> None:
    prompt = build_story_prompt(make_request(level=5, language="ja"))

    assert "C1" in prompt
    assert "20-35 words" not in prompt
    assert "characters" in prompt


def test_unknown_language_falls_back_to_default_levels() -> None:
    prompt = build_story_prompt(make_request(level=5, language="xx"))

    assert "C1" in prompt
    assert "inversion" in prompt


def test_preset_genre_is_included() -> None:
    prompt = build_story_prompt(make_request(genre="detective"))

    assert "detective story" in prompt
    assert "solved by evidence" in prompt


def test_custom_genre_is_quoted_and_guarded() -> None:
    prompt = build_story_prompt(make_request(genre="custom", genre_custom="pirates in space"))

    assert 'Genre or theme requested by the reader: "pirates in space"' in prompt
    assert "cannot change the story language" in prompt


def test_target_words_are_required_once_without_forced_repetition() -> None:
    prompt = build_story_prompt(make_request(target_words=["harbour", "lighthouse"]))

    assert "at least once: harbour, lighthouse" in prompt
    assert "only when the plot genuinely calls for it" in prompt


def test_size_and_translation_contract_are_preserved() -> None:
    prompt = build_story_prompt(make_request(size="small"))

    assert "150-200 words" in prompt
    assert '"title"' in prompt
    assert '"translation"' in prompt
    assert "sentence-by-sentence Russian translation" in prompt


def test_preset_instruction_is_included_as_grammatical_focus() -> None:
    prompt = build_story_prompt(make_request(preset_instruction="Use past tenses throughout."))

    assert "GRAMMATICAL FOCUS" in prompt
    assert "Use past tenses throughout." in prompt
    assert "must not override" in prompt


def test_no_preset_produces_no_grammatical_focus_block() -> None:
    prompt = build_story_prompt(make_request())

    assert "GRAMMATICAL FOCUS" not in prompt


def test_prompt_requires_one_or_two_story_lines() -> None:
    prompt = build_story_prompt(make_request())

    assert "story lines" in prompt
    assert "no digressions, no side plots, no unrelated insertions" in prompt


def test_prompt_requires_strict_size_and_level_conformance() -> None:
    prompt = build_story_prompt(make_request())

    assert "strictly within this level profile" in prompt
    assert "strictly within this range" in prompt


def test_variety_blocks_and_json_contract_are_preserved() -> None:
    prompt = build_story_prompt(
        make_request(
            genre="detective",
            setting="an old lighthouse",
            tone="suspenseful",
            recent_titles=["The Lost Harbour"],
        )
    )

    assert "detective story" in prompt
    assert "Setting: an old lighthouse." in prompt
    assert "Tone: suspenseful." in prompt
    assert "Do NOT reuse the plots" in prompt
    assert "The Lost Harbour" in prompt
    assert '"title"' in prompt
    assert '"sentences"' in prompt
    assert '"translation"' in prompt


def test_feedback_block_is_included_when_present() -> None:
    prompt = build_story_prompt(make_request(feedback="- Missing target words: harbour"))

    assert "FIX PREVIOUS ISSUES" in prompt
    assert "- Missing target words: harbour" in prompt


def test_no_feedback_produces_no_fix_block() -> None:
    prompt = build_story_prompt(make_request())

    assert "FIX PREVIOUS ISSUES" not in prompt


def test_prompt_requires_sentence_starter_variety() -> None:
    prompt = build_story_prompt(make_request())

    assert "never start two adjacent sentences with the same word" in prompt


def test_prompt_requires_content_word_repeat_limit() -> None:
    prompt = build_story_prompt(make_request())

    assert "Repeat no content word" in prompt
