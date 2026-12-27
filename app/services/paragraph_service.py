import random
from sqlalchemy import func
from ..extensions import db
from ..models import TypingPassage

DIFFICULTIES = ["easy", "medium", "hard", "very_hard"]
LANGUAGES = ["english"]


def normalize_difficulty(value: str) -> str:
    v = (value or "easy").strip().lower().replace(" ", "_").replace("-", "_")
    return v if v in DIFFICULTIES else "easy"


def normalize_language(value: str) -> str:
    v = (value or "english").strip().lower()
    aliases = {"en": "english"}
    v = aliases.get(v, v)
    return v if v in LANGUAGES else "english"


def estimate_required_chars(duration_seconds: int) -> int:
    # generous buffer for fast typists (~200 WPM = 1000 chars/min)
    minutes = max(1, int(duration_seconds)) / 60.0
    return int(minutes * 1200) + 200


def get_passages_query(difficulty: str, language: str, active_only: bool = True):
    q = TypingPassage.query.filter_by(difficulty=difficulty, language=language)
    if active_only:
        q = q.filter_by(is_active=True)
    return q


def pick_passages(difficulty: str, language: str, duration_seconds: int = 60, exclude_ids=None, limit=None):
    difficulty = normalize_difficulty(difficulty)
    language = normalize_language(language)
    exclude_ids = set(exclude_ids or [])

    base_q = get_passages_query(difficulty, language)
    candidates = base_q.filter(~TypingPassage.id.in_(exclude_ids)).all() if exclude_ids else base_q.all()

    # If we've excluded everything, reset.
    if not candidates:
        candidates = base_q.all()

    if not candidates:
        return []

    random.shuffle(candidates)

    required = estimate_required_chars(duration_seconds)
    selected = []
    total_chars = 0
    for p in candidates:
        selected.append(p)
        total_chars += len(p.text or "") + 1
        if limit and len(selected) >= limit:
            break
        if not limit and total_chars >= required:
            break

    # If still not enough (e.g. long custom durations), cycle through shuffled copies
    # so continuous typing never runs out of text.
    if not limit and total_chars < required and candidates:
        cycle = 0
        while total_chars < required and cycle < 20:
            extra = list(candidates)
            random.shuffle(extra)
            for p in extra:
                selected.append(p)
                total_chars += len(p.text or "") + 2
                if total_chars >= required:
                    break
            cycle += 1

    return selected


def assemble_text(passages: list[TypingPassage]) -> str:
    parts = [(p.text or "").strip() for p in passages if (p.text or "").strip()]
    return "\n\n".join(parts)


def get_passage_bundle(difficulty: str, language: str, duration_seconds: int = 60, exclude_ids=None):
    passages = pick_passages(difficulty, language, duration_seconds, exclude_ids=exclude_ids)
    if not passages:
        return {
            "difficulty": normalize_difficulty(difficulty),
            "language": normalize_language(language),
            "duration_seconds": duration_seconds,
            "passages": [],
            "text": "",
            "word_count": 0,
            "char_count": 0,
        }
    text = assemble_text(passages)
    return {
        "difficulty": normalize_difficulty(difficulty),
        "language": normalize_language(language),
        "duration_seconds": duration_seconds,
        "passages": [
            {
                "id": p.id,
                "title": p.title,
                "difficulty": p.difficulty,
                "language": p.language,
                "category": p.category,
                "word_count": p.word_count,
                "char_count": p.char_count,
            }
            for p in passages
        ],
        "text": text,
        "word_count": len(text.split()),
        "char_count": len(text),
    }


def get_random_preview(difficulty: str, language: str, exclude_ids=None):
    difficulty = normalize_difficulty(difficulty)
    language = normalize_language(language)
    q = get_passages_query(difficulty, language)
    if exclude_ids:
        q2 = q.filter(~TypingPassage.id.in_(set(exclude_ids)))
        passage = q2.order_by(func.random()).first() or q.order_by(func.random()).first()
    else:
        passage = q.order_by(func.random()).first()
    if not passage:
        return None
    preview = (passage.text or "").strip()
    if len(preview) > 220:
        preview = preview[:220].rsplit(" ", 1)[0] + "..."
    return {
        "id": passage.id,
        "title": passage.title,
        "difficulty": passage.difficulty,
        "language": passage.language,
        "category": passage.category,
        "word_count": passage.word_count,
        "char_count": passage.char_count,
        "preview": preview,
    }
