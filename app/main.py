"""Flask entry point. APP_VERSION / BROKEN env vars let the lab simulate releases."""
import os
import time
from flask import Flask, jsonify, request
from app.registration import (StudentRepository, ValidationError,
                              DuplicateStudentError)
from app.fees import compute_fee
from app.quiz import generate_test


def create_app():
    app = Flask(__name__)
    repo = StudentRepository()
    version = os.environ.get("APP_VERSION", "1.0.0")
    broken = os.environ.get("BROKEN") == "1"
    degrade_after = float(os.environ.get("DEGRADE_AFTER", 0))  # simulate a latent fault
    started = time.time()

    @app.before_request
    def latent_fault():
        if broken or (degrade_after and time.time() - started > degrade_after):
            return jsonify(error="internal error", version=version), 500

    @app.get("/health")
    def health():
        if broken:
            return jsonify(status="unhealthy", version=version), 500
        return jsonify(status="ok", version=version, students=repo.count())

    @app.post("/api/register")
    def register():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="JSON object expected"), 400
        try:
            s = repo.register(data.get("name"), data.get("email"), data.get("phone"),
                              data.get("fsc_marks"), data.get("age"))
        except ValidationError as e:
            return jsonify(error=str(e)), 400
        except DuplicateStudentError:
            return jsonify(error="Email already registered"), 409
        return jsonify(s.to_dict()), 201

    @app.get("/api/fee")
    def fee():
        try:
            discount = float(request.args.get("discount", 0))
            late_days = int(request.args.get("late_days", 0))
        except ValueError:
            return jsonify(error="discount must be a number and late_days an integer"), 400
        try:
            amount = compute_fee(request.args.get("plan", ""), discount, late_days)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        return jsonify(amount=amount)

    @app.get("/api/quiz")
    def quiz():
        try:
            subjects = request.args.get("subjects", "").split(",")
            items = generate_test(subjects, int(request.args.get("n", 5)), seed=request.args.get("seed", type=int))
        except ValueError as e:
            return jsonify(error=str(e)), 400
        return jsonify(questions=[{"subject": s, "q": q} for s, q, _ in items])

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
