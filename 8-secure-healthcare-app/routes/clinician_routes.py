import logging
from functools import wraps
from flask import Blueprint, abort, render_template, request, flash, session, redirect, url_for
from auth_helpers import login_required, role_required
from db.mongo_records import (
    search_patient_records,
    get_patient_record,
    create_patient_record,
    add_consultation_note,
    edit_consultation_note,
    add_prescription,
    add_appointment,
    update_patient_basic_details
)
from validators import (
    validate_patient_id,
    validate_name,
    validate_age,
    validate_sex,
    validate_yes_no,
    validate_text_field,
    validate_date
)

clinician_bp = Blueprint("clinician", __name__, url_prefix="/clinician")


def existing_patient_required(view_func):
    """Stop early if the patient does not exist, so nothing is reported as saved when it wasn't."""
    @wraps(view_func)
    def wrapped_view(patient_id, *args, **kwargs):
        valid, _ = validate_patient_id(patient_id)
        if not valid:
            abort(404)
        if get_patient_record(patient_id) is None:
            flash("Patient record not found.")
            logging.warning("Clinician %s requested missing patient %s", session.get("username"), patient_id)
            return redirect(url_for("clinician.dashboard"))
        return view_func(patient_id, *args, **kwargs)
    return wrapped_view


def read_details_form():
    """Read and check the fields shared by the create and update forms. Returns (details, error)."""
    details = {name: request.form.get(name, "").strip() for name in [
        "full_name", "age", "blood_pressure", "cholesterol", "fasting_blood_sugar",
        "exercise_angina", "resting_ecg", "medical_history"]}

    checks = [validate_name(details["full_name"]), validate_age(details["age"])]
    checks += [validate_text_field(details[name], label, 1, 200) for name, label in [
        ("blood_pressure", "Blood pressure"),
        ("cholesterol", "Cholesterol"),
        ("resting_ecg", "Resting ECG"),
        ("medical_history", "Medical history")
    ]]
    checks += [validate_yes_no(details["fasting_blood_sugar"], "Fasting blood sugar"),
               validate_yes_no(details["exercise_angina"], "Exercise-induced angina")]
    for valid, message in checks:
        if not valid:
            return None, message
    details["age"] = int(details["age"])
    return details, None


@clinician_bp.route("/dashboard", methods=["GET", "POST"])
@login_required
@role_required("clinician")
def dashboard():
    results = []

    if request.method == "POST":
        patient_id = request.form.get("patient_id", "").strip()
        full_name = request.form.get("full_name", "").strip()

        if patient_id:
            valid_patient_id, message = validate_patient_id(patient_id)
            if not valid_patient_id:
                flash(message)
                logging.warning("Invalid patient search by clinician %s", session.get("username"))
                return render_template("clinician_dashboard.html", results=[])

        if full_name:
            valid_name, message = validate_name(full_name)
            if not valid_name:
                flash(message)
                return render_template("clinician_dashboard.html", results=[])

        if not patient_id and not full_name:
            flash("Enter a patient ID or a name to search.")
            return render_template("clinician_dashboard.html", results=[])

        results = search_patient_records(
            patient_id=patient_id if patient_id else None,
            full_name=full_name if full_name else None
        )

        logging.info(
            "Clinician %s searched records (patient_id=%s, by name: %s), %s found",
            session.get("username"),
            patient_id or "-",
            "yes" if full_name else "no",        # patient names are kept out of the log
            len(results)
        )

    return render_template("clinician_dashboard.html", results=results)


@clinician_bp.route("/patient/new", methods=["POST"])
@login_required
@role_required("clinician")
def create_patient():
    patient_id = request.form.get("patient_id", "").strip()
    sex = request.form.get("sex", "").strip()
    details, message = read_details_form()

    for valid, error in [validate_patient_id(patient_id), validate_sex(sex)]:
        if not valid:
            message = error
    if message:
        flash(message)
        return redirect(url_for("clinician.dashboard"))

    if not create_patient_record({"patient_id": patient_id, "sex": sex, **details}):
        flash("That patient ID is already in use.")
        return redirect(url_for("clinician.dashboard"))

    logging.info("Clinician %s created patient record %s", session.get("username"), patient_id)
    flash("Patient record created successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))


@clinician_bp.route("/patient/<patient_id>")
@login_required
@role_required("clinician")
@existing_patient_required
def view_patient(patient_id):
    record = get_patient_record(patient_id)
    logging.info("Clinician %s viewed patient record %s", session.get("username"), patient_id)
    return render_template("clinician_patient.html", record=record)


@clinician_bp.route("/patient/<patient_id>/update", methods=["POST"])
@login_required
@role_required("clinician")
@existing_patient_required
def update_patient(patient_id):
    updates, message = read_details_form()
    if message:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    update_patient_basic_details(patient_id, updates)
    logging.info("Clinician %s updated patient record %s", session.get("username"), patient_id)
    flash("Patient details updated successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))


@clinician_bp.route("/patient/<patient_id>/add_note", methods=["POST"])
@login_required
@role_required("clinician")
@existing_patient_required
def add_note(patient_id):
    note = request.form.get("note", "").strip()
    date = request.form.get("date", "").strip()

    valid_note, message = validate_text_field(note, "Consultation note", 3, 500)
    if not valid_note:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    valid_date_value, message = validate_date(date)
    if not valid_date_value:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    add_consultation_note(patient_id, session.get("username"), note, date)
    logging.info("Clinician %s added consultation note to patient %s", session.get("username"), patient_id)
    flash("Consultation note added successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))


@clinician_bp.route("/patient/<patient_id>/edit_note/<int:index>", methods=["POST"])
@login_required
@role_required("clinician")
@existing_patient_required
def edit_note(patient_id, index):
    note = request.form.get("note", "").strip()

    valid_note, message = validate_text_field(note, "Consultation note", 3, 500)
    if not valid_note:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    if not edit_consultation_note(patient_id, index, session.get("username"), note):
        flash("Consultation note not found.")
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    logging.info("Clinician %s edited consultation note %s of patient %s",
                 session.get("username"), index + 1, patient_id)
    flash("Consultation note updated successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))


@clinician_bp.route("/patient/<patient_id>/add_prescription", methods=["POST"])
@login_required
@role_required("clinician")
@existing_patient_required
def add_new_prescription(patient_id):
    drug = request.form.get("drug", "").strip()
    dosage = request.form.get("dosage", "").strip()
    date = request.form.get("date", "").strip()

    for field_value, field_name in [
        (drug, "Drug"),
        (dosage, "Dosage")
    ]:
        valid, message = validate_text_field(field_value, field_name, 2, 100)
        if not valid:
            flash(message)
            return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    valid_date_value, message = validate_date(date)
    if not valid_date_value:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    add_prescription(patient_id, drug, dosage, date)
    logging.info("Clinician %s added prescription to patient %s", session.get("username"), patient_id)
    flash("Prescription added successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))


@clinician_bp.route("/patient/<patient_id>/add_appointment", methods=["POST"])
@login_required
@role_required("clinician")
@existing_patient_required
def add_new_appointment(patient_id):
    date = request.form.get("date", "").strip()
    details = request.form.get("details", "").strip()

    valid_date_value, message = validate_date(date)
    if not valid_date_value:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    valid_details, message = validate_text_field(details, "Appointment details", 3, 200)
    if not valid_details:
        flash(message)
        return redirect(url_for("clinician.view_patient", patient_id=patient_id))

    add_appointment(patient_id, date, details)
    logging.info("Clinician %s added appointment to patient %s", session.get("username"), patient_id)
    flash("Appointment added successfully.", "success")
    return redirect(url_for("clinician.view_patient", patient_id=patient_id))
