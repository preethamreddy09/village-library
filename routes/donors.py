from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Donor
from routes.auth import login_required
from routes.catalog import upload_cover_to_supabase, is_allowed_file

donors_bp = Blueprint("donors", __name__)


def read_donor_form():
    """Returns (data, error_message)."""
    name = request.form.get("name", "").strip()
    summary = request.form.get("summary", "").strip()
    date_str = request.form.get("donation_date", "").strip()

    if not name:
        return None, "Donor name is required."
    try:
        donation_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None, "Please enter a valid date."

    return {"name": name, "summary": summary, "donation_date": donation_date}, None


@donors_bp.route("/donors")
def donors_home():
    donors = Donor.query.order_by(Donor.donation_date.desc(), Donor.id.desc()).all()
    return render_template("donors.html", donors=donors)


@donors_bp.route("/add-donor", methods=["GET", "POST"])
@login_required
def add_donor():
    if request.method == "POST":
        data, error = read_donor_form()
        if error:
            flash(error)
            return render_template("donor_form.html", today=date.today().isoformat())

        photo_url = None
        file = request.files.get("photo")
        if file and file.filename and is_allowed_file(file.filename):
            photo_url, upload_error = upload_cover_to_supabase(file)
            if photo_url is None:
                flash(f"Donor saved, but the photo failed to upload: {upload_error}")

        db.session.add(Donor(photo=photo_url, **data))
        db.session.commit()

        flash(f'"{data["name"]}" added.')
        return redirect(url_for("donors.donors_home"))

    return render_template("donor_form.html", today=date.today().isoformat())


@donors_bp.route("/edit-donor/<int:donor_id>", methods=["GET", "POST"])
@login_required
def edit_donor(donor_id):
    donor = Donor.query.get_or_404(donor_id)

    if request.method == "POST":
        data, error = read_donor_form()
        if error:
            flash(error)
            return render_template("donor_form.html", donor=donor, today=date.today().isoformat())

        file = request.files.get("photo")
        if file and file.filename and is_allowed_file(file.filename):
            photo_url, upload_error = upload_cover_to_supabase(file)
            if photo_url:
                donor.photo = photo_url
            else:
                flash(f"Changes saved, but the photo failed to upload: {upload_error}")

        for field, value in data.items():
            setattr(donor, field, value)
        db.session.commit()

        flash(f'"{data["name"]}" updated.')
        return redirect(url_for("donors.donors_home"))

    return render_template("donor_form.html", donor=donor, today=date.today().isoformat())