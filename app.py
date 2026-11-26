from pathlib import Path

import pandas as pd
from flask import Flask, Response, render_template, request

import secrets
from tempfile import TemporaryDirectory
from uuid import uuid4

from flask import flash, redirect, session, url_for
from data_loader import read_staffing_csv

app = Flask(__name__)

# Temporary storage for this local development session.
upload_storage = TemporaryDirectory(prefix="workforce-dashboard-")
UPLOAD_FOLDER = Path(upload_storage.name)

app.config["SECRET_KEY"] = secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

DATA_FILE = Path(__file__).resolve().parent / "data" / "staffing.csv"


@app.route("/", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        uploaded_file = request.files.get("staffing_file")

        if uploaded_file is None or not uploaded_file.filename:
            flash("Please choose a CSV file.", "error")
            return redirect(url_for("dashboard"))

        if not uploaded_file.filename.lower().endswith(".csv"):
            flash("Please choose a file ending in .csv.", "error")
            return redirect(url_for("dashboard"))

        try:
            uploaded_data = read_staffing_csv(uploaded_file.stream)
        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for("dashboard"))

        upload_id = uuid4().hex
        upload_path = UPLOAD_FOLDER / f"{upload_id}.csv"

        uploaded_data.to_csv(upload_path, index=False)

        previous_id = session.get("upload_id")

        if previous_id:
            previous_path = UPLOAD_FOLDER / f"{previous_id}.csv"
            previous_path.unlink(missing_ok=True)

        session["upload_id"] = upload_id

        flash(
            f"Imported {len(uploaded_data)} activity records successfully.",
            "success",
        )

        return redirect(url_for("dashboard"))

    upload_id = session.get("upload_id")
    active_file = DATA_FILE

    if upload_id:
        uploaded_path = UPLOAD_FOLDER / f"{upload_id}.csv"

        if uploaded_path.is_file():
            active_file = uploaded_path
        else:
            session.pop("upload_id", None)

    staffing = read_staffing_csv(active_file)

    departments = sorted(staffing["department"].unique())
    dates = sorted(staffing["date"].unique())

    selected_department = request.args.get("department", "")
    selected_date = request.args.get("date", "")

    # Ignore filter values that are not in the data.
    if selected_department not in departments:
        selected_department = ""

    if selected_date not in dates:
        selected_date = ""

    filtered = staffing.copy()

    if selected_department:
        filtered = filtered[
            filtered["department"] == selected_department
        ]

    if selected_date:
        filtered = filtered[
            filtered["date"] == selected_date
        ]

        # Build dropdown options after the existing department and date filters.
    status_options = sorted(filtered["status"].unique())
    agent_options = sorted(filtered["agent_id"].unique())

    selected_status = request.args.get("status", "")
    selected_agent = request.args.get("agent", "")

    if selected_status in status_options:
        filtered = filtered[filtered["status"] == selected_status]

    if selected_agent in agent_options:
        filtered = filtered[filtered["agent_id"] == selected_agent]

        # Calculate the overview from the main department and date filters.
    total_agents = filtered["agent_id"].nunique()
    total_hours = filtered["hours"].sum()
    available_hours = filtered.loc[
        filtered["status"] == "Available", "hours"
    ].sum()
    available_percentage = (
        available_hours / total_hours * 100 if total_hours > 0 else 0
    )

    # Time Distribution and Hours by Status share these controls.
    
    status_order = request.args.get("status_order", "")

    status_totals = filtered.groupby("status")["hours"].sum()

    if status_order in ("asc", "desc"):
        status_totals = status_totals.sort_values(
            ascending=status_order == "asc", kind="stable"
        )

    hours_by_status = status_totals.to_dict()

    # Agent Activity has its own controls.
    agent_options = sorted(filtered["agent_id"].unique())
    activity_departments = sorted(filtered["department"].unique())
    selected_agent = request.args.get("agent", "")
    activity_department = request.args.get("activity_department", "")
    activity_order = request.args.get("activity_order", "")

    activity = filtered.sort_values(["date", "department", "agent_id", "status"])
    if selected_agent in agent_options:
        activity = activity[activity["agent_id"] == selected_agent]
    if activity_department in activity_departments:
        activity = activity[activity["department"] == activity_department]
    if activity_order in ("asc", "desc"):
        activity = activity.sort_values(
            "hours", ascending=activity_order == "asc", kind="stable"
        )

    if request.args.get("download") == "csv":
        return Response(
            activity.to_csv(index=False),
            mimetype="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="workforce-activity.csv"'
            },
        )

    activity_records = activity.to_dict(orient="records")

    return render_template(
        "index.html",
        total_agents=total_agents,
        total_hours=round(float(total_hours), 1),
        available_percentage=round(float(available_percentage), 1),
        hours_by_status=hours_by_status,
        departments=departments,
        dates=dates,
        selected_department=selected_department,
        selected_date=selected_date,
        activity_records=activity_records,
        status_options=status_options,
        agent_options=agent_options,
        activity_departments=activity_departments,
    )

@app.errorhandler(413)
def upload_too_large(error):
    flash("The file is too large. Please upload a CSV under 2 MB.", "error")
    return redirect(url_for("dashboard"))

@app.route("/reset-data", methods=["POST"])
def reset_data():
    upload_id = session.pop("upload_id", None)

    if upload_id:
        upload_path = UPLOAD_FOLDER / f"{upload_id}.csv"
        upload_path.unlink(missing_ok=True)

    flash("Switched back to the sample staffing data.", "success")
    return redirect(url_for("dashboard"))