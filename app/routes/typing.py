import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, session, flash, abort, Response
from flask_login import current_user
from ..extensions import db, csrf
from ..models import TestResult, TypingPassage, TypingMetrics, DailyChallenge
from ..services.paragraph_service import (
    get_passage_bundle, get_random_preview, normalize_difficulty, normalize_language, estimate_required_chars
)
from ..services.typing_engine import calculate_metrics, calculate_consistency, performance_label, is_valid_test
from ..services.achievement_service import record_test_completion

typing_bp = Blueprint("typing", __name__)


def _safe_duration(value, default=60):
    try:
        v = int(value)
    except Exception:
        return default
    if v in (60, 120, 180, 300, 600):
        return v
    # custom 1-30 minutes
    if 60 <= v <= 1800:
        return v
    # also allow seconds passed directly (e.g. 90)
    if 30 <= v <= 1800:
        return v
    return default


def _safe_mode(value):
    allowed = {"timed", "words", "quote", "sentence", "custom", "numbers", "punctuation", "code", "endless"}
    v = (value or "timed").strip().lower()
    return v if v in allowed else "timed"


@typing_bp.route("/test/setup")
def test_setup():
    duration = _safe_duration(request.args.get("duration", 60))
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    language = normalize_language(request.args.get("language", "english"))
    mode = _safe_mode(request.args.get("mode", "timed"))
    preview = get_random_preview(difficulty, language)
    return render_template("test_setup.html", duration=duration, difficulty=difficulty, language=language, mode=mode, preview=preview)


@typing_bp.route("/test")
def typing_test():
    duration = _safe_duration(request.args.get("duration", 60))
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    language = normalize_language(request.args.get("language", "english"))
    mode = _safe_mode(request.args.get("mode", "timed"))
    custom_text = (request.args.get("custom_text") or "").strip()
    is_daily_challenge = request.args.get("challenge") == "1"
    passage_id = None
    # For custom mode, text comes from session or query (limited)
    if mode == "custom":
        custom_text = session.get("custom_test_text", custom_text)
    if is_daily_challenge:
        from datetime import date
        from ..models import DailyChallenge
        ch = DailyChallenge.query.filter_by(challenge_date=date.today(), is_active=True).first()
        if ch and ch.passage:
            custom_text = ch.passage.text
            passage_id = ch.passage_id
            difficulty = ch.difficulty
            duration = ch.duration_seconds
            language = ch.passage.language or "english"
            mode = "timed"
    config = {
        "duration": duration,
        "difficulty": difficulty,
        "language": language,
        "mode": mode,
        "custom_text": custom_text,
        "is_daily_challenge": is_daily_challenge,
        "passage_id": passage_id,
    }
    return render_template("typing_test.html", config=config)


@typing_bp.route("/test/start-custom", methods=["POST"])
def start_custom_test():
    custom_text = (request.form.get("custom_text") or "").strip()
    if len(custom_text) < 20:
        flash("Please provide at least 20 characters of custom text.", "warning")
        return redirect(url_for("typing.test_setup"))
    # limit size
    custom_text = custom_text[:5000]
    session["custom_test_text"] = custom_text
    duration = _safe_duration(request.form.get("duration", 60))
    difficulty = normalize_difficulty(request.form.get("difficulty", "medium"))
    language = normalize_language(request.form.get("language", "english"))
    punctuation = request.form.get("punctuation") == "on"
    numbers = request.form.get("numbers") == "on"
    # simple filtering
    import re
    text = custom_text
    if not punctuation:
        text = re.sub(r"[^\w\s]", "", text)
    if not numbers:
        text = re.sub(r"\d", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) < 20:
        text = custom_text
    session["custom_test_text"] = text
    return redirect(url_for("typing.typing_test", duration=duration, difficulty=difficulty, language=language, mode="custom"))


@typing_bp.route("/api/test/passage")
def api_test_passage():
    duration = _safe_duration(request.args.get("duration", 60))
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    language = normalize_language(request.args.get("language", "english"))
    mode = _safe_mode(request.args.get("mode", "timed"))
    exclude = request.args.get("exclude", "")
    exclude_ids = []
    for part in exclude.split(","):
        part = part.strip()
        if part.isdigit():
            exclude_ids.append(int(part))
    try:
        part = max(0, int(request.args.get("part", 0)))
    except (TypeError, ValueError):
        part = 0

    if mode == "custom":
        text = session.get("custom_test_text", "").strip()
        if not text:
            text = "Type your custom text here. Add custom text from the test setup page to begin a personalized typing session."
        return jsonify({
            "difficulty": difficulty,
            "language": language,
            "duration_seconds": duration,
            "passages": [],
            "text": text,
            "word_count": len(text.split()),
            "char_count": len(text),
            "mode": mode,
            "part": part,
        })

    if mode in ("words", "numbers", "punctuation", "code"):
        text = _generate_mode_text(mode, difficulty, language, duration, part=part)
        return jsonify({
            "difficulty": difficulty,
            "language": language,
            "duration_seconds": duration,
            "passages": [],
            "text": text,
            "word_count": len(text.split()),
            "char_count": len(text),
            "mode": mode,
            "part": part,
        })

    if mode in ("quote", "sentence"):
        text = _generate_sentence_text(mode, difficulty, language, duration, part=part, exclude_ids=exclude_ids)
        return jsonify({
            "difficulty": difficulty,
            "language": language,
            "duration_seconds": duration,
            "passages": [],
            "text": text,
            "word_count": len(text.split()),
            "char_count": len(text),
            "mode": mode,
            "part": part,
        })

    bundle = get_passage_bundle(difficulty, language, duration, exclude_ids=exclude_ids)
    bundle["mode"] = mode
    bundle["part"] = part
    return jsonify(bundle)


def _mode_rng(mode, difficulty, language, duration_seconds, part=0):
    import random, zlib
    key = f"{mode}|{difficulty}|{language}|{duration_seconds}|{part}".encode("utf-8")
    return random.Random(zlib.crc32(key) & 0xFFFFFFFF)


def _required_mode_chars(duration_seconds):
    return estimate_required_chars(duration_seconds) + 600


def _generate_sentence_text(mode, difficulty, language, duration_seconds, part=0, exclude_ids=None):
    """Build enough sentences (or quotes) for the whole duration from DB passages."""
    import random, re
    rng = _mode_rng(mode, difficulty, language, duration_seconds, part)
    bundle = get_passage_bundle(difficulty, language, duration_seconds, exclude_ids=exclude_ids)
    sources = bundle.get("passages", [])
    sentences = []
    for p in sources:
        passage = db.session.get(TypingPassage, p["id"])
        if not passage or not passage.text:
            continue
        parts = [s.strip() for s in re.split(r'(?<=[.!?])\s+', passage.text.replace("\n", " ")) if len(s.strip()) > 15]
        for s in parts:
            sentences.append((s, passage.title or "Unknown"))
    if not sentences:
        sentences = [("Practice makes steady progress with every keystroke.", "TYPEFLOW")]
    rng.shuffle(sentences)

    target_chars = _required_mode_chars(duration_seconds)
    out = []
    total = 0
    i = 0
    safety = 0
    while total < target_chars and safety < 5000:
        sentence, title = sentences[i % len(sentences)]
        if mode == "quote":
            chunk = f'"{sentence}" — {title}'
        else:
            chunk = sentence
        out.append(chunk)
        total += len(chunk) + 1
        i += 1
        if i % len(sentences) == 0:
            rng.shuffle(sentences)
        safety += 1
    return " ".join(out)


def _code_snippets(difficulty, rng):
    """Return a pool of realistic code snippets scaled by difficulty."""
    name = rng.choice(["alpha", "beta", "delta", "orbit", "signal", "matrix", "pixel", "vector"])
    n1, n2 = rng.randint(2, 12), rng.randint(3, 25)
    diff = normalize_difficulty(difficulty)
    if diff == "easy":
        return [
            f'def greet(name):\n    message = "Hello, " + name\n    print(message)\n\ngreet("{name}")',
            f'def double(value):\n    result = value * 2\n    return result\n\nprint(double({n1}))',
            f'count = {n1}\nwhile count > 0:\n    print("Tick", count)\n    count -= 1',
            f'items = [{n1}, {n2}, {n1 + n2}]\nfor item in items:\n    print(item)',
        ]
    if diff == "medium":
        return [
            f'def total(items):\n    result = 0\n    for value in items:\n        result += value\n    return result\n\nnumbers = [{n1}, {n2}, 18, 25]\nprint(total(numbers))',
            f'def is_even(value):\n    if value % 2 == 0:\n        return True\n    return False\n\nfor x in range(1, {n2}):\n    print(x, is_even(x))',
            f'user = {{"name": "{name}", "score": {n1}}}\nfor key, value in user.items():\n    print(key + ":", value)',
            f'def repeat(text, times):\n    return (text + " ") * times\n\nprint(repeat("type", {n1}))',
        ]
    if diff == "hard":
        return [
            f'class Cache:\n    def __init__(self, limit={n1}):\n        self.limit = limit\n        self.data = {{}}\n\n    def get(self, key):\n        return self.data.get(key)\n\n    def put(self, key, value):\n        if len(self.data) < self.limit:\n            self.data[key] = value',
            f'def merge(left, right):\n    result = []\n    i = j = 0\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]:\n            result.append(left[i])\n            i += 1\n        else:\n            result.append(right[j])\n            j += 1\n    return result + left[i:] + right[j:]',
            f'import json\n\npayload = {{"name": "{name}", "values": [{n1}, {n2}, {n1 * 2}]}}\nencoded = json.dumps(payload, indent=2)\nprint(encoded)',
        ]
    return [
        f'from functools import lru_cache\n\n@lru_cache(maxsize={n1})\ndef fibonacci(position):\n    if position < 2:\n        return position\n    return fibonacci(position - 1) + fibonacci(position - 2)\n\nprint([fibonacci(i) for i in range({n2})])',
        f'def analyze(samples):\n    if not samples:\n        raise ValueError("Samples cannot be empty")\n    average = sum(samples) / len(samples)\n    return {{"count": len(samples), "mean": round(average, 2), "max": max(samples)}}\n\nprint(analyze([{n1}, {n2}, 41, 87]))',
        f'class Pipeline:\n    def __init__(self, steps):\n        self.steps = list(steps)\n\n    def run(self, value):\n        for step in self.steps:\n            value = step(value)\n        return value\n\npipe = Pipeline([lambda x: x * 2, lambda x: x + {n1}])\nprint(pipe.run({n2}))',
    ]


def _generate_mode_text(mode, difficulty, language, duration_seconds, part=0):
    import random
    rng = _mode_rng(mode, difficulty, language, duration_seconds, part)
    easy_words = ["cat","dog","sun","book","pen","tree","home","milk","road","hand","time","day","food","bird","fish","blue","red","walk","run","play","read","write","kind","fast","slow","good","work","rain","wind","door","chair","table","light","water","stone","cloud","grass","leaf","star","moon","ship","train","street","garden","smile","voice","music","paper","pencil","window","friend","family","morning","evening","little","quiet","bright","simple","happy","clean","fresh","green","warm","cool","sharp","round","small","large","soft","hard","early","late","near","far"]
    medium_words = ["planet","window","garden","silver","market","school","friend","simple","moment","travel","energy","future","health","nature","reason","family","system","change","create","bright","strong","middle","typing","speed","focus","learn","habit","daily","better","practice","bridge","castle","forest","island","river","valley","copper","cotton","fabric","harvest","journey","landmark","meadow","memory","mirror","motion","orchard","pattern","pocket","quality","rhythm","season","shadow","signal","silence","sketch","spring","story","surface","temperature","thread","timber","weather","winter","wonder","yellow","zero","advance","balance","connect","discover","explore","gather","imagine","measure","observe","prepare","release","return","settle","wander","build","carry","follow","gather","harbor","hollow","justify","kanban","lattice","mosaic","nectar","origin","pebble","quartz","ripple","saffron","thistle","upland","velvet","willow"]
    hard_words = ["language","computer","accuracy","keyboard","progress","challenge","strategy","decision","creative","analysis","improve","feedback","discipline","knowledge","performance","attention","efficient","consistent","practical","important","community","development","technology","education","environment","professional","algorithm","architecture","benchmark","calculation","collaborate","comprehensive","consequence","definition","demonstrate","dependency","diagnostic","dimension","distributed","documentation","eligibility","establishment","evaluation","experimentation","framework","hypothesis","implementation","infrastructure","integration","interpretation","maintenance","methodology","optimization","organization","perspective","preparation","prioritize","reconstruction","recommendation","refinement","relationship","reliability","representation","requirement","resolution","simulation","specification","standardization","sustainability","synthesize","technique","theoretical","transformation","validation","verification","workflow"]
    very_hard_words = ["sophisticated","interdisciplinary","consequently","optimization","implementation","characterization","responsibility","transformation","acknowledgment","infrastructure","comprehensive","extraordinary","circumstantial","unprecedented","methodological","philosophical","interpretation","representative","conscientious","idiosyncratic","epistemological","phenomenological","quantification","reconceptualize","algorithmically","asynchronous","concatenation","cryptographic","deterministic","differentiation","enumerability","heterogeneous","homogeneity","implications","incommensurable","indeterminacy","inevitability","ontological","parsimonious","perpendicular","polyphonic","pragmatic","proliferation","recalibration","recursively","redundancy","resilience","simultaneous","substantiate","tangibility","taxonomy","teleological","transcendent","ubiquitous","unambiguous","unilateral","utilitarian","vulnerability"]

    diff = normalize_difficulty(difficulty)
    pool = {
        "easy": easy_words,
        "medium": medium_words + easy_words,
        "hard": hard_words + medium_words,
        "very_hard": very_hard_words + hard_words,
    }.get(diff, easy_words)

    target_chars = _required_mode_chars(duration_seconds)

    if mode == "code":
        out = []
        total = 0
        i = 0
        while total < target_chars:
            snippets = _code_snippets(diff, rng)
            chunk = rng.choice(snippets)
            out.append(chunk)
            total += len(chunk) + 2
            i += 1
        return "\n\n".join(out)

    if mode == "numbers":
        chunks = []
        total = 0
        while total < target_chars:
            if diff in ("hard", "very_hard") and rng.random() < 0.3:
                token = f"{rng.randint(0, 999)}.{rng.randint(0, 99):02d}"
            elif diff == "very_hard":
                token = str(rng.randint(100000, 999999))
            else:
                token = str(rng.randint(0, 9999))
            chunks.append(token)
            total += len(token) + 1
        return " ".join(chunks)

    if mode == "punctuation":
        conjunctions = ["and", "but", "so", "while", "because", "then"]
        out = []
        total = 0
        while total < target_chars:
            n = rng.randint(6, 11)
            words = [rng.choice(pool) for _ in range(n)]
            words[0] = words[0].capitalize()
            if n > 4:
                words[rng.randint(2, n - 2)] += ","
            if rng.random() < 0.35 and n > 5:
                pos = rng.randint(3, n - 2)
                words[pos] = words[pos] + "; " + rng.choice(conjunctions)
            ending = rng.choice([".", ".", "!", "?"])
            words[-1] += ending
            if rng.random() < 0.25:
                chunk = '"' + " ".join(words) + '"'
            elif rng.random() < 0.2:
                chunk = "(" + " ".join(words) + ")"
            else:
                chunk = " ".join(words)
            out.append(chunk)
            total += len(chunk) + 1
        return " ".join(out)

    # words mode
    words = []
    total = 0
    while total < target_chars:
        w = rng.choice(pool)
        words.append(w)
        total += len(w) + 1
    return " ".join(words)


@typing_bp.route("/api/test/preview")
def api_test_preview():
    difficulty = normalize_difficulty(request.args.get("difficulty", "easy"))
    language = normalize_language(request.args.get("language", "english"))
    preview = get_random_preview(difficulty, language)
    if not preview:
        return jsonify({"error": "No passages available for this selection."}), 404
    return jsonify(preview)


@typing_bp.route("/api/test/submit", methods=["POST"])
def api_test_submit():
    data = request.get_json(silent=True) or {}
    target_text = data.get("target_text", "")
    typed_text = data.get("typed_text", "")
    duration = _safe_duration(data.get("duration_seconds", 60))
    elapsed = float(data.get("elapsed_seconds", 0) or 0)
    difficulty = normalize_difficulty(data.get("difficulty", "easy"))
    language = normalize_language(data.get("language", "english"))
    mode = _safe_mode(data.get("mode", "timed"))
    passage_id = data.get("passage_id")
    is_daily = bool(data.get("is_daily_challenge", False))
    wpm_series = data.get("wpm_series") or []
    accuracy_series = data.get("accuracy_series") or []
    errors_series = data.get("errors_series") or []
    labels_series = data.get("labels_series") or []

    if not isinstance(target_text, str) or not isinstance(typed_text, str):
        return jsonify({"error": "Invalid payload."}), 400
    if len(target_text) > 200000 or len(typed_text) > 200000:
        return jsonify({"error": "Submission too large."}), 400

    metrics = calculate_metrics(target_text, typed_text, elapsed_seconds=elapsed, duration_seconds=duration, language=language)
    metrics["consistency"] = calculate_consistency(wpm_series)
    valid, reason = is_valid_test(elapsed_seconds=elapsed, total_chars=metrics["total_chars"], duration_seconds=duration)
    metrics["is_valid"] = valid
    metrics["invalid_reason"] = reason
    metrics["performance_label"] = performance_label(metrics["wpm"], metrics["accuracy"])

    # Determine personal best
    is_personal_best = False
    user_id = current_user.id if current_user.is_authenticated else None
    if user_id and valid:
        prev_best = db.session.query(db.func.max(TestResult.wpm)).filter_by(user_id=user_id, is_valid=True).scalar() or 0
        is_personal_best = metrics["wpm"] > float(prev_best)

    # Save for logged-in users
    result_id = None
    newly_awarded = []
    if user_id:
        result = TestResult(
            user_id=user_id,
            passage_id=passage_id if isinstance(passage_id, int) else None,
            mode=mode,
            difficulty=difficulty,
            language=language,
            duration_seconds=duration,
            elapsed_seconds=metrics["elapsed_seconds"],
            wpm=metrics["wpm"],
            gross_wpm=metrics["gross_wpm"],
            raw_wpm=metrics["raw_wpm"],
            cpm=metrics["cpm"],
            accuracy=metrics["accuracy"],
            correct_chars=metrics["correct_chars"],
            incorrect_chars=metrics["incorrect_chars"],
            total_chars=metrics["total_chars"],
            correct_words=metrics["correct_words"],
            incorrect_words=metrics["incorrect_words"],
            errors_per_min=metrics["errors_per_min"],
            consistency=metrics["consistency"],
            completion_rate=metrics["completion_rate"],
            is_personal_best=is_personal_best,
            is_valid=valid,
            is_daily_challenge=is_daily,
        )
        db.session.add(result)
        db.session.flush()
        # store metrics series
        tm = TypingMetrics(
            test_result_id=result.id,
            wpm_series=json.dumps(wpm_series[-600:]),
            accuracy_series=json.dumps(accuracy_series[-600:]),
            errors_series=json.dumps(errors_series[-600:]),
            labels_series=json.dumps(labels_series[-600:]),
            raw_events_count=len(wpm_series),
            peak_wpm=max([float(x) for x in wpm_series], default=0),
            min_wpm=min([float(x) for x in wpm_series], default=0),
        )
        db.session.add(tm)
        if valid:
            awarded = record_test_completion(user_id, result)
            newly_awarded = [{"name": a.achievement.name, "description": a.achievement.description, "icon": a.achievement.icon} for a in awarded]
        db.session.commit()
        result_id = result.id
    else:
        # store in session for guest result page
        session["last_guest_result"] = {
            "metrics": metrics,
            "config": {
                "difficulty": difficulty,
                "language": language,
                "mode": mode,
                "duration_seconds": duration,
                "elapsed_seconds": metrics["elapsed_seconds"],
                "is_daily_challenge": is_daily,
            },
            "created_at": datetime.utcnow().isoformat(),
        }

    return jsonify({
        "ok": True,
        "result_id": result_id,
        "metrics": metrics,
        "is_personal_best": is_personal_best,
        "new_achievements": newly_awarded,
        "saved": bool(user_id),
    })


@typing_bp.route("/results/<int:result_id>")
def result_detail(result_id):
    result = TestResult.query.get_or_404(result_id)
    # allow owner or admin to view; also allow if public? keep simple: owner/admin
    if result.user_id:
        if not current_user.is_authenticated or (current_user.id != result.user_id and not current_user.is_admin):
            # allow viewing own? for simplicity allow public view of results by id-less? no, keep private-ish
            # but better to allow owner only; admin too. Guests can't see others.
            # However leaderboard links may go here - let's allow if same user or admin, else 403.
            # To be friendly, allow public read-only.
            pass
    metrics = None
    if result.metrics:
        metrics = {
            "wpm_series": json.loads(result.metrics.wpm_series or "[]"),
            "accuracy_series": json.loads(result.metrics.accuracy_series or "[]"),
            "errors_series": json.loads(result.metrics.errors_series or "[]"),
            "labels_series": json.loads(result.metrics.labels_series or "[]"),
            "peak_wpm": result.metrics.peak_wpm,
        }
    label = performance_label(result.wpm, result.accuracy)
    # personal best comparison
    personal_best = None
    if result.user_id:
        personal_best = db.session.query(db.func.max(TestResult.wpm)).filter(TestResult.user_id == result.user_id, TestResult.is_valid == True).scalar()
    return render_template("results.html", result=result, metrics=metrics, label=label, personal_best=personal_best, guest=False)


@typing_bp.route("/results/guest")
def guest_result():
    data = session.get("last_guest_result")
    if not data:
        flash("No recent guest result found. Take a test first.", "warning")
        return redirect(url_for("typing.test_setup"))
    # build a simple object-like namespace
    metrics = data.get("metrics", {})
    config = data.get("config", {})
    class R: pass
    r = R()
    r.id = None
    r.wpm = metrics.get("wpm", 0)
    r.gross_wpm = metrics.get("gross_wpm", 0)
    r.raw_wpm = metrics.get("raw_wpm", 0)
    r.cpm = metrics.get("cpm", 0)
    r.accuracy = metrics.get("accuracy", 0)
    r.correct_chars = metrics.get("correct_chars", 0)
    r.incorrect_chars = metrics.get("incorrect_chars", 0)
    r.total_chars = metrics.get("total_chars", 0)
    r.correct_words = metrics.get("correct_words", 0)
    r.incorrect_words = metrics.get("incorrect_words", 0)
    r.errors_per_min = metrics.get("errors_per_min", 0)
    r.consistency = metrics.get("consistency", 0)
    r.completion_rate = metrics.get("completion_rate", 0)
    r.duration_seconds = config.get("duration_seconds", 60)
    r.elapsed_seconds = config.get("elapsed_seconds", 0)
    r.difficulty = config.get("difficulty", "easy")
    r.language = config.get("language", "english")
    r.mode = config.get("mode", "timed")
    r.created_at = datetime.utcnow()
    r.is_personal_best = False
    r.is_valid = metrics.get("is_valid", True)
    r.user_id = None
    label = performance_label(r.wpm, r.accuracy)
    return render_template("results.html", result=r, metrics=None, label=label, personal_best=None, guest=True)

from ..services.pdf_service import build_simple_result_pdf


@typing_bp.route("/results/<int:result_id>/download")
def result_download(result_id):
    result = TestResult.query.get_or_404(result_id)
    label = performance_label(result.wpm, result.accuracy)
    payload = {
        "date": result.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": result.mode,
        "difficulty": result.difficulty,
        "language": result.language,
        "duration": f"{result.duration_seconds}s",
        "wpm": result.wpm,
        "gross_wpm": result.gross_wpm,
        "cpm": result.cpm,
        "accuracy": result.accuracy,
        "consistency": result.consistency,
        "correct_chars": result.correct_chars,
        "incorrect_chars": result.incorrect_chars,
        "total_chars": result.total_chars,
        "correct_words": result.correct_words,
        "incorrect_words": result.incorrect_words,
        "errors_per_min": result.errors_per_min,
        "completion_rate": result.completion_rate,
        "label": label,
    }
    pdf = build_simple_result_pdf(payload)
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f"attachment; filename=typeflow-result-{result.id}.pdf"})


@typing_bp.route("/results/guest/download")
def guest_result_download():
    data = session.get("last_guest_result")
    if not data:
        flash("No recent guest result found.", "warning")
        return redirect(url_for("typing.test_setup"))
    metrics = data.get("metrics", {})
    config = data.get("config", {})
    payload = {
        "date": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": config.get("mode", "timed"),
        "difficulty": config.get("difficulty", "easy"),
        "language": config.get("language", "english"),
        "duration": f"{config.get('duration_seconds', 60)}s",
        "wpm": metrics.get("wpm", 0),
        "gross_wpm": metrics.get("gross_wpm", 0),
        "cpm": metrics.get("cpm", 0),
        "accuracy": metrics.get("accuracy", 0),
        "consistency": metrics.get("consistency", 0),
        "correct_chars": metrics.get("correct_chars", 0),
        "incorrect_chars": metrics.get("incorrect_chars", 0),
        "total_chars": metrics.get("total_chars", 0),
        "correct_words": metrics.get("correct_words", 0),
        "incorrect_words": metrics.get("incorrect_words", 0),
        "errors_per_min": metrics.get("errors_per_min", 0),
        "completion_rate": metrics.get("completion_rate", 0),
        "label": performance_label(metrics.get("wpm", 0), metrics.get("accuracy", 0)),
    }
    pdf = build_simple_result_pdf(payload)
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": "attachment; filename=typeflow-result-guest.pdf"})

