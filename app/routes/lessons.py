from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user, login_required
from ..extensions import db
from ..models import Lesson, UserProgress
from ..services.achievement_service import get_or_create_progress

lessons_bp = Blueprint("lessons", __name__, url_prefix="/lessons")


@lessons_bp.route("/")
def index():
    lessons = Lesson.query.filter_by(is_published=True).order_by(Lesson.order_index.asc(), Lesson.id.asc()).all()
    completed = set()
    if current_user.is_authenticated:
        progress = get_or_create_progress(current_user.id)
        completed = set([s for s in (progress.completed_lessons or "").split(",") if s.strip()])
    return render_template("lessons.html", lessons=lessons, completed=completed)


@lessons_bp.route("/<slug>")
def detail(slug):
    lesson = Lesson.query.filter_by(slug=slug, is_published=True).first_or_404()
    lessons = Lesson.query.filter_by(is_published=True).order_by(Lesson.order_index.asc(), Lesson.id.asc()).all()
    completed = set()
    if current_user.is_authenticated:
        progress = get_or_create_progress(current_user.id)
        completed = set([s for s in (progress.completed_lessons or "").split(",") if s.strip()])
    # next/prev
    idx = next((i for i, l in enumerate(lessons) if l.id == lesson.id), None)
    prev_lesson = lessons[idx - 1] if idx is not None and idx > 0 else None
    next_lesson = lessons[idx + 1] if idx is not None and idx < len(lessons) - 1 else None
    return render_template("lesson_detail.html", lesson=lesson, completed=completed, prev_lesson=prev_lesson, next_lesson=next_lesson)


@lessons_bp.route("/<slug>/complete", methods=["POST"])
@login_required
def complete(slug):
    lesson = Lesson.query.filter_by(slug=slug, is_published=True).first_or_404()
    progress = get_or_create_progress(current_user.id)
    completed = set([s for s in (progress.completed_lessons or "").split(",") if s.strip()])
    completed.add(str(lesson.id))
    progress.completed_lessons = ",".join(sorted(completed))
    db.session.commit()
    flash(f"Lesson '{lesson.title}' marked as completed.", "success")
    return redirect(url_for("lessons.detail", slug=slug))
