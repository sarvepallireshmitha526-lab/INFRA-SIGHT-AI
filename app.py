
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for
)

from database.connection import get_connection
from werkzeug.utils import secure_filename

from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date
import uuid


# -----------------------------------------
# 1. APPLICATION CONFIGURATION
# -----------------------------------------

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}


# -----------------------------------------
# 2. FILE VALIDATION
# -----------------------------------------

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# -----------------------------------------
# 3. HOME DASHBOARD
# -----------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# -----------------------------------------
# 4. APPLICATION HEALTH CHECK
# -----------------------------------------

@app.route("/health")
def health():

    return {
        "project": "INFRA SIGHT AI",
        "status": "running",
        "version": "0.2.0"
    }


# -----------------------------------------
# 5. FETCH SOLAR PROJECTS
# -----------------------------------------

def get_projects():

    connection = get_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                applicant_name,
                project_type,
                state,
                district,
                location,
                capacity_mw,
                application_status,
                created_at
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# 6. SOLARFLOW APPLICATION SYSTEM
# -----------------------------------------

@app.route("/solarflow", methods=["GET", "POST"])
def solarflow():

    success_message = None
    error_message = None

    if request.method == "POST":

        project_name = request.form.get(
            "project_name", ""
        ).strip()

        applicant_name = request.form.get(
            "applicant_name", ""
        ).strip()

        project_type = request.form.get(
            "project_type", ""
        ).strip()

        state = request.form.get(
            "state", ""
        ).strip()

        district = request.form.get(
            "district", ""
        ).strip()

        location = request.form.get(
            "location", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        try:

            capacity_mw = Decimal(
                request.form.get("capacity_mw", "").strip()
            )

            if not capacity_mw.is_finite() or capacity_mw <= 0:
                raise InvalidOperation

        except (InvalidOperation, ValueError):

            capacity_mw = None

        allowed_types = [
            "Rooftop Solar",
            "Ground-mounted Solar",
            "Floating Solar"
        ]

        if not all([
            project_name,
            applicant_name,
            project_type,
            state,
            district,
            location,
            capacity_mw
        ]):

            error_message = (
                "Please complete all required fields "
                "with valid values."
            )

        elif project_type not in allowed_types:

            error_message = "Please select a valid project type."

        else:

            connection = None
            cursor = None

            try:

                connection = get_connection()
                cursor = connection.cursor()

                cursor.execute("""
                    INSERT INTO solar_projects (
                        project_name,
                        applicant_name,
                        project_type,
                        state,
                        district,
                        location,
                        capacity_mw,
                        description
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                """, (
                    project_name,
                    applicant_name,
                    project_type,
                    state,
                    district,
                    location,
                    capacity_mw,
                    description
                ))

                connection.commit()

                return redirect(
                    url_for("solarflow", saved="1")
                )

            except Exception:

                if connection:
                    connection.rollback()

                app.logger.exception(
                    "Solar project registration failed"
                )

                error_message = (
                    "Application could not be saved. "
                    "Please check the server log."
                )

            finally:

                if cursor:
                    cursor.close()

                if connection:
                    connection.close()

    if request.args.get("saved") == "1":

        success_message = (
            "Solar project application registered successfully!"
        )

    try:

        projects = get_projects()

    except Exception:

        app.logger.exception(
            "Could not retrieve solar projects"
        )

        projects = []

        if not error_message:
            error_message = "Unable to load project records."

    return render_template(
        "solarflow.html",
        projects=projects,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 7. APPLICATION STATUS MANAGEMENT
# -----------------------------------------

@app.route(
    "/solarflow/<int:project_id>/status",
    methods=["GET", "POST"]
)
def update_project_status(project_id):

    connection = None
    cursor = None

    allowed_statuses = [
        "Submitted",
        "Under Review",
        "Approved",
        "Rejected"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                applicant_name,
                application_status
            FROM solar_projects
            WHERE project_id = %s;
        """, (project_id,))

        project_row = cursor.fetchone()

        if not project_row:
            return "Solar project not found.", 404

        project = {
            "project_id": project_row[0],
            "project_name": project_row[1],
            "applicant_name": project_row[2],
            "application_status": project_row[3]
        }

        if request.method == "POST":

            new_status = request.form.get(
                "application_status", ""
            ).strip()

            if new_status not in allowed_statuses:
                return "Invalid application status.", 400

            cursor.execute("""
                UPDATE solar_projects
                SET application_status = %s
                WHERE project_id = %s;
            """, (new_status, project_id))

            connection.commit()

            return redirect(
                url_for(
                    "update_project_status",
                    project_id=project_id,
                    updated="1"
                )
            )

        return render_template(
            "status.html",
            project=project,
            allowed_statuses=allowed_statuses,
            success_message=(
                "Application status updated successfully!"
                if request.args.get("updated") == "1"
                else None
            )
        )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Application status update failed"
        )

        return "Unable to update application status.", 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# -----------------------------------------
# 8. TECHNICAL FEASIBILITY ASSESSMENT
# -----------------------------------------

@app.route(
    "/solarflow/feasibility",
    methods=["GET", "POST"]
)
def technical_feasibility():

    connection = None
    cursor = None

    projects = []
    success_message = None
    error_message = None

    allowed_suitability = ["High", "Moderate", "Low"]
    allowed_shading = ["Low", "Moderate", "High"]

    allowed_conditions = [
        "Suitable",
        "Requires Preparation",
        "Unsuitable"
    ]

    allowed_results = [
        "Pending",
        "Feasible",
        "Not Feasible",
        "Needs Review"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT project_id, project_name, district
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2]
            }
            for row in project_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                available_area = Decimal(
                    request.form.get(
                        "available_area_acres", ""
                    ).strip()
                )

                estimated_generation = Decimal(
                    request.form.get(
                        "estimated_generation_mwh", ""
                    ).strip()
                )

            except (ValueError, InvalidOperation):

                project_id = None
                available_area = None
                estimated_generation = None

            site_suitability = request.form.get(
                "site_suitability", ""
            ).strip()

            shading_level = request.form.get(
                "shading_level", ""
            ).strip()

            site_condition = request.form.get(
                "site_condition", ""
            ).strip()

            assessment_status = request.form.get(
                "assessment_status", ""
            ).strip()

            assessor_name = request.form.get(
                "assessor_name", ""
            ).strip()

            assessment_remarks = request.form.get(
                "assessment_remarks", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            valid_numbers = (
                available_area is not None
                and estimated_generation is not None
                and available_area.is_finite()
                and estimated_generation.is_finite()
                and available_area > 0
                and estimated_generation >= 0
            )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,
                valid_numbers,
                site_suitability in allowed_suitability,
                shading_level in allowed_shading,
                site_condition in allowed_conditions,
                assessment_status in allowed_results,
                assessor_name
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid assessment details "
                    "in all required fields."
                )

            else:

                cursor.execute("""
                    INSERT INTO technical_assessments (
                        project_id,
                        available_area_acres,
                        site_suitability,
                        shading_level,
                        site_condition,
                        estimated_generation_mwh,
                        assessment_status,
                        assessment_remarks,
                        assessor_name
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    available_area,
                    site_suitability,
                    shading_level,
                    site_condition,
                    estimated_generation,
                    assessment_status,
                    assessment_remarks,
                    assessor_name
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "technical_feasibility",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Technical feasibility assessment saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Technical feasibility assessment failed"
        )

        error_message = (
            "Unable to process the assessment. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "feasibility.html",
        projects=projects,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 9. TECHNICAL FEASIBILITY ASSESSMENT HISTORY
# -----------------------------------------

@app.route("/solarflow/feasibility/history")
def feasibility_history():

    connection = None
    cursor = None

    assessments = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                ta.assessment_id,
                ta.project_id,
                sp.project_name,
                sp.district,
                ta.available_area_acres,
                ta.site_suitability,
                ta.shading_level,
                ta.site_condition,
                ta.estimated_generation_mwh,
                ta.assessment_status,
                ta.assessment_remarks,
                ta.assessor_name,
                ta.assessed_at
            FROM technical_assessments ta
            INNER JOIN solar_projects sp
                ON ta.project_id = sp.project_id
            ORDER BY ta.assessed_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        assessments = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve feasibility assessment history"
        )

        error_message = "Unable to load assessment history."

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "feasibility_history.html",
        assessments=assessments,
        error_message=error_message
    )


# -----------------------------------------
# 10. INDIVIDUAL TECHNICAL ASSESSMENT REPORT
# -----------------------------------------

@app.route(
    "/solarflow/feasibility/<int:assessment_id>/report"
)
def assessment_report(assessment_id):

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                ta.assessment_id,
                ta.project_id,
                ta.available_area_acres,
                ta.site_suitability,
                ta.shading_level,
                ta.site_condition,
                ta.estimated_generation_mwh,
                ta.assessment_status,
                ta.assessment_remarks,
                ta.assessor_name,
                ta.assessed_at,
                sp.project_name,
                sp.applicant_name,
                sp.project_type,
                sp.state,
                sp.district,
                sp.location,
                sp.capacity_mw,
                sp.description,
                sp.application_status,
                sp.created_at
            FROM technical_assessments ta
            INNER JOIN solar_projects sp
                ON ta.project_id = sp.project_id
            WHERE ta.assessment_id = %s;
        """, (assessment_id,))

        row = cursor.fetchone()

        if not row:
            return "Technical assessment report not found.", 404

        columns = [
            column[0]
            for column in cursor.description
        ]

        assessment = dict(zip(columns, row))

    except Exception:

        app.logger.exception(
            "Could not retrieve technical assessment report"
        )

        return (
            "Unable to generate the technical assessment report.",
            500
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "assessment_report.html",
        assessment=assessment
    )


# -----------------------------------------
# 11. GRID CONNECTIVITY ASSESSMENT
# -----------------------------------------

@app.route(
    "/solarflow/grid-connectivity",
    methods=["GET", "POST"]
)
def grid_connectivity():

    connection = None
    cursor = None

    projects = []
    success_message = None
    error_message = None

    allowed_connection_types = [
        "Transmission",
        "Distribution"
    ]

    allowed_statuses = [
        "Pending",
        "Feasible",
        "Not Feasible",
        "Needs Review"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                district,
                capacity_mw
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2],
                "capacity_mw": row[3]
            }
            for row in project_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                substation_voltage = Decimal(
                    request.form.get(
                        "substation_voltage_kv", ""
                    ).strip()
                )

                connection_voltage = Decimal(
                    request.form.get(
                        "connection_voltage_kv", ""
                    ).strip()
                )

                distance = Decimal(
                    request.form.get(
                        "distance_km", ""
                    ).strip()
                )

                available_capacity = Decimal(
                    request.form.get(
                        "available_capacity_mw", ""
                    ).strip()
                )

            except (ValueError, InvalidOperation):

                project_id = None
                substation_voltage = None
                connection_voltage = None
                distance = None
                available_capacity = None

            nearest_substation = request.form.get(
                "nearest_substation", ""
            ).strip()

            grid_operator = request.form.get(
                "grid_operator", ""
            ).strip()

            connection_type = request.form.get(
                "connection_type", ""
            ).strip()

            assessment_status = request.form.get(
                "assessment_status", ""
            ).strip()

            assessor_name = request.form.get(
                "assessor_name", ""
            ).strip()

            assessment_remarks = request.form.get(
                "assessment_remarks", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            numeric_values = [
                substation_voltage,
                connection_voltage,
                distance,
                available_capacity
            ]

            valid_numbers = all(
                value is not None and value.is_finite()
                for value in numeric_values
            )

            if valid_numbers:

                valid_numbers = (
                    substation_voltage > 0
                    and connection_voltage > 0
                    and distance >= 0
                    and available_capacity >= 0
                )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,
                valid_numbers,
                nearest_substation,
                grid_operator,
                connection_type in allowed_connection_types,
                assessment_status in allowed_statuses,
                assessor_name
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid grid connectivity details "
                    "in all required fields."
                )

            else:

                cursor.execute("""
                    INSERT INTO grid_connectivity_assessments (
                        project_id,
                        nearest_substation,
                        substation_voltage_kv,
                        connection_voltage_kv,
                        distance_km,
                        grid_operator,
                        available_capacity_mw,
                        connection_type,
                        assessment_status,
                        assessor_name,
                        assessment_remarks
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    nearest_substation,
                    substation_voltage,
                    connection_voltage,
                    distance,
                    grid_operator,
                    available_capacity,
                    connection_type,
                    assessment_status,
                    assessor_name,
                    assessment_remarks
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "grid_connectivity",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Grid connectivity assessment saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Grid connectivity assessment failed"
        )

        error_message = (
            "Unable to process grid connectivity assessment. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "grid_connectivity.html",
        projects=projects,
        allowed_connection_types=allowed_connection_types,
        allowed_statuses=allowed_statuses,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 12. GRID CONNECTIVITY ASSESSMENT HISTORY
# -----------------------------------------

@app.route("/solarflow/grid-connectivity/history")
def grid_connectivity_history():

    connection = None
    cursor = None

    assessments = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                gca.connectivity_assessment_id,
                gca.project_id,
                sp.project_name,
                sp.district,
                sp.capacity_mw,
                gca.nearest_substation,
                gca.substation_voltage_kv,
                gca.connection_voltage_kv,
                gca.distance_km,
                gca.grid_operator,
                gca.available_capacity_mw,
                gca.connection_type,
                gca.assessment_status,
                gca.assessor_name,
                gca.assessment_remarks,
                gca.assessed_at
            FROM grid_connectivity_assessments gca
            INNER JOIN solar_projects sp
                ON gca.project_id = sp.project_id
            ORDER BY gca.assessed_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        assessments = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve grid connectivity history"
        )

        error_message = (
            "Unable to load grid connectivity history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "grid_connectivity_history.html",
        assessments=assessments,
        error_message=error_message
    )


# -----------------------------------------
# 13. SOLAR INSTALLATION MANAGEMENT
# -----------------------------------------

@app.route(
    "/solarflow/installation",
    methods=["GET", "POST"]
)
def solar_installation():

    connection = None
    cursor = None

    projects = []
    success_message = None
    error_message = None

    allowed_statuses = [
        "Planning",
        "In Progress",
        "On Hold",
        "Completed",
        "Cancelled"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                district,
                capacity_mw,
                application_status
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2],
                "capacity_mw": row[3],
                "application_status": row[4]
            }
            for row in project_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                installed_capacity = Decimal(
                    request.form.get(
                        "installed_capacity_mw", "0"
                    ).strip()
                )

                progress = Decimal(
                    request.form.get(
                        "progress_percentage", "0"
                    ).strip()
                )

                start_date = date.fromisoformat(
                    request.form.get(
                        "installation_start_date", ""
                    ).strip()
                )

                expected_date_input = request.form.get(
                    "expected_completion_date", ""
                ).strip()

                actual_date_input = request.form.get(
                    "actual_completion_date", ""
                ).strip()

                expected_date = (
                    date.fromisoformat(expected_date_input)
                    if expected_date_input else None
                )

                actual_date = (
                    date.fromisoformat(actual_date_input)
                    if actual_date_input else None
                )

            except (ValueError, InvalidOperation):

                project_id = None
                installed_capacity = None
                progress = None
                start_date = None
                expected_date = None
                actual_date = None

            contractor_name = request.form.get(
                "contractor_name", ""
            ).strip()

            contractor_contact = request.form.get(
                "contractor_contact", ""
            ).strip()

            equipment_details = request.form.get(
                "equipment_details", ""
            ).strip()

            installation_status = request.form.get(
                "installation_status", ""
            ).strip()

            installation_remarks = request.form.get(
                "installation_remarks", ""
            ).strip()

            recorded_by = request.form.get(
                "recorded_by", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            valid_numbers = (
                installed_capacity is not None
                and progress is not None
                and installed_capacity.is_finite()
                and progress.is_finite()
                and installed_capacity >= 0
                and progress >= 0
                and progress <= 100
            )

            valid_dates = (
                start_date is not None
                and (
                    expected_date is None
                    or expected_date >= start_date
                )
                and (
                    actual_date is None
                    or actual_date >= start_date
                )
            )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,
                contractor_name,
                valid_numbers,
                valid_dates,
                installation_status in allowed_statuses,
                recorded_by
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid installation details. "
                    "Check the project, dates, capacity and progress."
                )

            else:

                cursor.execute("""
                    INSERT INTO solar_installations (
                        project_id,
                        contractor_name,
                        contractor_contact,
                        installation_start_date,
                        expected_completion_date,
                        actual_completion_date,
                        installed_capacity_mw,
                        progress_percentage,
                        equipment_details,
                        installation_status,
                        installation_remarks,
                        recorded_by
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    contractor_name,
                    contractor_contact or None,
                    start_date,
                    expected_date,
                    actual_date,
                    installed_capacity,
                    progress,
                    equipment_details or None,
                    installation_status,
                    installation_remarks or None,
                    recorded_by
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "solar_installation",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Solar installation record saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Solar installation registration failed"
        )

        error_message = (
            "Unable to save installation details. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "installation.html",
        projects=projects,
        allowed_statuses=allowed_statuses,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 14. SOLAR INSTALLATION HISTORY
# -----------------------------------------

@app.route("/solarflow/installation/history")
def installation_history():

    connection = None
    cursor = None

    installations = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                si.installation_id,
                si.project_id,
                sp.project_name,
                sp.district,
                sp.state,
                sp.capacity_mw,
                si.contractor_name,
                si.contractor_contact,
                si.installation_start_date,
                si.expected_completion_date,
                si.actual_completion_date,
                si.installed_capacity_mw,
                si.progress_percentage,
                si.equipment_details,
                si.installation_status,
                si.installation_remarks,
                si.recorded_by,
                si.created_at,
                si.updated_at
            FROM solar_installations si
            INNER JOIN solar_projects sp
                ON si.project_id = sp.project_id
            ORDER BY si.created_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        installations = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve solar installation history"
        )

        error_message = (
            "Unable to load installation history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "installation_history.html",
        installations=installations,
        error_message=error_message
    )


# -----------------------------------------
# 15. SOLAR INSPECTION REGISTRATION
# -----------------------------------------

@app.route(
    "/solarflow/inspection",
    methods=["GET", "POST"]
)
def solar_inspection():

    connection = None
    cursor = None

    projects = []
    installations = []

    success_message = None
    error_message = None

    allowed_inspection_types = [
        "Initial Inspection",
        "Progress Inspection",
        "Safety Inspection",
        "Final Inspection"
    ]

    allowed_check_results = [
        "Passed",
        "Failed",
        "Needs Review"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1]
            }
            for row in project_rows
        ]

        cursor.execute("""
            SELECT
                si.installation_id,
                si.project_id,
                sp.project_name,
                si.installation_status
            FROM solar_installations si
            INNER JOIN solar_projects sp
                ON si.project_id = sp.project_id
            ORDER BY si.created_at DESC;
        """)

        installation_rows = cursor.fetchall()

        installations = [
            {
                "installation_id": row[0],
                "project_id": row[1],
                "project_name": row[2],
                "installation_status": row[3]
            }
            for row in installation_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                installation_id = int(
                    request.form.get("installation_id", "")
                )

                inspection_date = date.fromisoformat(
                    request.form.get(
                        "inspection_date", ""
                    ).strip()
                )

                next_date_input = request.form.get(
                    "next_inspection_date", ""
                ).strip()

                next_inspection_date = (
                    date.fromisoformat(next_date_input)
                    if next_date_input else None
                )

            except ValueError:

                project_id = None
                installation_id = None
                inspection_date = None
                next_inspection_date = None

            inspector_name = request.form.get(
                "inspector_name", ""
            ).strip()

            inspection_type = request.form.get(
                "inspection_type", ""
            ).strip()

            safety_check = request.form.get(
                "safety_check", ""
            ).strip()

            equipment_check = request.form.get(
                "equipment_check", ""
            ).strip()

            structural_check = request.form.get(
                "structural_check", ""
            ).strip()

            inspection_result = request.form.get(
                "inspection_result", ""
            ).strip()

            inspection_remarks = request.form.get(
                "inspection_remarks", ""
            ).strip()

            corrective_actions = request.form.get(
                "corrective_actions", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            matching_installations = [
                installation
                for installation in installations
                if (
                    installation["installation_id"]
                    == installation_id
                    and installation["project_id"]
                    == project_id
                )
            ]

            valid_dates = (
                inspection_date is not None
                and (
                    next_inspection_date is None
                    or next_inspection_date >= inspection_date
                )
            )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,

                bool(matching_installations),

                valid_dates,

                bool(inspector_name),

                inspection_type in allowed_inspection_types,

                safety_check in allowed_check_results,

                equipment_check in allowed_check_results,

                structural_check in allowed_check_results,

                inspection_result in allowed_check_results
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid inspection details. "
                    "Check the project, installation, inspection "
                    "type, checklist results and dates."
                )

            else:

                cursor.execute("""
                    INSERT INTO solar_inspections (
                        project_id,
                        installation_id,
                        inspection_date,
                        inspector_name,
                        inspection_type,
                        safety_check,
                        equipment_check,
                        structural_check,
                        inspection_result,
                        inspection_remarks,
                        corrective_actions,
                        next_inspection_date
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    installation_id,
                    inspection_date,
                    inspector_name,
                    inspection_type,
                    safety_check,
                    equipment_check,
                    structural_check,
                    inspection_result,
                    inspection_remarks or None,
                    corrective_actions or None,
                    next_inspection_date
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "solar_inspection",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Solar inspection record saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Solar inspection registration failed"
        )

        error_message = (
            "Unable to save the inspection record. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "inspection.html",
        projects=projects,
        installations=installations,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 16. SOLAR INSPECTION HISTORY
# -----------------------------------------

@app.route("/solarflow/inspection/history")
def inspection_history():

    connection = None
    cursor = None

    inspections = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                si.inspection_id,
                si.project_id,
                sp.project_name,
                sp.district,
                si.installation_id,
                sin.installation_status,
                si.inspection_date,
                si.inspector_name,
                si.inspection_type,
                si.safety_check,
                si.equipment_check,
                si.structural_check,
                si.inspection_result,
                si.inspection_remarks,
                si.corrective_actions,
                si.next_inspection_date,
                si.recorded_at
            FROM solar_inspections si
            INNER JOIN solar_projects sp
                ON si.project_id = sp.project_id
            INNER JOIN solar_installations sin
                ON si.installation_id = sin.installation_id
            ORDER BY
                si.inspection_date DESC,
                si.recorded_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        inspections = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve solar inspection history"
        )

        error_message = (
            "Unable to load inspection history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "inspection_history.html",
        inspections=inspections,
        error_message=error_message
    )


# -----------------------------------------
# 17. SOLAR COMMISSIONING REGISTRATION
# -----------------------------------------

@app.route(
    "/solarflow/commissioning",
    methods=["GET", "POST"]
)
def solar_commissioning():

    connection = None
    cursor = None

    projects = []
    installations = []

    success_message = None
    error_message = None

    allowed_commissioning_statuses = [
        "Pending",
        "Under Testing",
        "Commissioned",
        "Failed",
        "Needs Review"
    ]

    allowed_synchronization_statuses = [
        "Completed",
        "Pending",
        "Failed"
    ]

    allowed_performance_results = [
        "Passed",
        "Failed",
        "Needs Review"
    ]

    allowed_safety_clearances = [
        "Approved",
        "Pending",
        "Rejected"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                district
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2]
            }
            for row in project_rows
        ]

        cursor.execute("""
            SELECT
                installation_id,
                project_id,
                installation_status,
                installed_capacity_mw
            FROM solar_installations
            ORDER BY created_at DESC;
        """)

        installation_rows = cursor.fetchall()

        installations = [
            {
                "installation_id": row[0],
                "project_id": row[1],
                "installation_status": row[2],
                "installed_capacity_mw": row[3]
            }
            for row in installation_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                installation_id = int(
                    request.form.get("installation_id", "")
                )

                commissioning_date = date.fromisoformat(
                    request.form.get(
                        "commissioning_date", ""
                    ).strip()
                )

                installed_capacity = Decimal(
                    request.form.get(
                        "installed_capacity_mw", ""
                    ).strip()
                )

                operational_capacity = Decimal(
                    request.form.get(
                        "operational_capacity_mw", ""
                    ).strip()
                )

            except (ValueError, InvalidOperation):

                project_id = None
                installation_id = None
                commissioning_date = None
                installed_capacity = None
                operational_capacity = None

            commissioning_engineer = request.form.get(
                "commissioning_engineer", ""
            ).strip()

            commissioning_status = request.form.get(
                "commissioning_status", ""
            ).strip()

            grid_synchronization = request.form.get(
                "grid_synchronization", ""
            ).strip()

            performance_test = request.form.get(
                "performance_test", ""
            ).strip()

            safety_clearance = request.form.get(
                "safety_clearance", ""
            ).strip()

            commissioning_remarks = request.form.get(
                "commissioning_remarks", ""
            ).strip()

            recorded_by = request.form.get(
                "recorded_by", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            matching_installations = [
                installation
                for installation in installations
                if (
                    installation["installation_id"]
                    == installation_id
                    and installation["project_id"]
                    == project_id
                )
            ]

            valid_numbers = (
                installed_capacity is not None
                and operational_capacity is not None
                and installed_capacity.is_finite()
                and operational_capacity.is_finite()
                and installed_capacity > 0
                and operational_capacity >= 0
                and operational_capacity <= installed_capacity
            )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,

                bool(matching_installations),

                commissioning_date is not None,

                bool(commissioning_engineer),

                valid_numbers,

                commissioning_status
                    in allowed_commissioning_statuses,

                grid_synchronization
                    in allowed_synchronization_statuses,

                performance_test
                    in allowed_performance_results,

                safety_clearance
                    in allowed_safety_clearances,

                bool(recorded_by)
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid commissioning details. "
                    "Check the selected project and installation, "
                    "capacity values and verification statuses."
                )

            else:

                cursor.execute("""
                    INSERT INTO solar_commissioning (
                        project_id,
                        installation_id,
                        commissioning_date,
                        commissioning_engineer,
                        commissioning_status,
                        installed_capacity_mw,
                        operational_capacity_mw,
                        grid_synchronization,
                        performance_test,
                        safety_clearance,
                        commissioning_remarks,
                        recorded_by
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    installation_id,
                    commissioning_date,
                    commissioning_engineer,
                    commissioning_status,
                    installed_capacity,
                    operational_capacity,
                    grid_synchronization,
                    performance_test,
                    safety_clearance,
                    commissioning_remarks or None,
                    recorded_by
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "solar_commissioning",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Solar commissioning record saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Solar commissioning registration failed"
        )

        error_message = (
            "Unable to save the commissioning record. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "commissioning.html",
        projects=projects,
        installations=installations,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 18. SOLAR COMMISSIONING HISTORY
# -----------------------------------------

@app.route("/solarflow/commissioning/history")
def commissioning_history():

    connection = None
    cursor = None

    commissioning_records = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                sc.commissioning_id,
                sc.project_id,
                sp.project_name,
                sc.installation_id,
                sc.commissioning_date,
                sc.commissioning_engineer,
                sc.installed_capacity_mw,
                sc.operational_capacity_mw,
                sc.grid_synchronization,
                sc.performance_test,
                sc.safety_clearance,
                sc.commissioning_status,
                sc.commissioning_remarks,
                sc.recorded_by,
                sc.recorded_at
            FROM solar_commissioning sc
            INNER JOIN solar_projects sp
                ON sc.project_id = sp.project_id
            INNER JOIN solar_installations si
                ON sc.installation_id = si.installation_id
            ORDER BY
                sc.commissioning_date DESC,
                sc.recorded_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        commissioning_records = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve solar commissioning history"
        )

        error_message = (
            "Unable to load commissioning history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "commissioning_history.html",
        commissioning_records=commissioning_records,
        error_message=error_message
    )


# -----------------------------------------
# 19. SOLAR MAINTENANCE REGISTRATION
# -----------------------------------------

@app.route(
    "/solarflow/maintenance",
    methods=["GET", "POST"]
)
def solar_maintenance():

    connection = None
    cursor = None

    projects = []
    installations = []

    success_message = None
    error_message = None

    allowed_maintenance_types = [
        "Preventive",
        "Corrective",
        "Emergency",
        "Routine"
    ]

    allowed_maintenance_statuses = [
        "Scheduled",
        "In Progress",
        "Completed",
        "On Hold"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                district
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2]
            }
            for row in project_rows
        ]

        cursor.execute("""
            SELECT
                installation_id,
                project_id,
                installation_status
            FROM solar_installations
            ORDER BY created_at DESC;
        """)

        installation_rows = cursor.fetchall()

        installations = [
            {
                "installation_id": row[0],
                "project_id": row[1],
                "installation_status": row[2]
            }
            for row in installation_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                installation_id = int(
                    request.form.get("installation_id", "")
                )

                maintenance_date = date.fromisoformat(
                    request.form.get(
                        "maintenance_date", ""
                    ).strip()
                )

                next_date_input = request.form.get(
                    "next_maintenance_date", ""
                ).strip()

                next_maintenance_date = (
                    date.fromisoformat(next_date_input)
                    if next_date_input else None
                )

                maintenance_cost = Decimal(
                    request.form.get(
                        "maintenance_cost", "0"
                    ).strip()
                )

            except (ValueError, InvalidOperation):

                project_id = None
                installation_id = None
                maintenance_date = None
                next_maintenance_date = None
                maintenance_cost = None

            maintenance_type = request.form.get(
                "maintenance_type", ""
            ).strip()

            issue_description = request.form.get(
                "issue_description", ""
            ).strip()

            maintenance_actions = request.form.get(
                "maintenance_actions", ""
            ).strip()

            technician_name = request.form.get(
                "technician_name", ""
            ).strip()

            maintenance_status = request.form.get(
                "maintenance_status", ""
            ).strip()

            performance_observation = request.form.get(
                "performance_observation", ""
            ).strip()

            recorded_by = request.form.get(
                "recorded_by", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            matching_installations = [
                installation
                for installation in installations
                if (
                    installation["installation_id"]
                    == installation_id
                    and installation["project_id"]
                    == project_id
                )
            ]

            valid_cost = (
                maintenance_cost is not None
                and maintenance_cost.is_finite()
                and maintenance_cost >= 0
            )

            valid_dates = (
                maintenance_date is not None
                and (
                    next_maintenance_date is None
                    or next_maintenance_date >= maintenance_date
                )
            )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,

                bool(matching_installations),

                maintenance_type in allowed_maintenance_types,

                valid_dates,

                valid_cost,

                bool(technician_name),

                maintenance_status in allowed_maintenance_statuses,

                bool(recorded_by)
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid maintenance details. "
                    "Check the selected project and installation, "
                    "maintenance type, dates, cost and required fields."
                )

            else:

                cursor.execute("""
                    INSERT INTO solar_maintenance (
                        project_id,
                        installation_id,
                        maintenance_type,
                        maintenance_date,
                        next_maintenance_date,
                        issue_description,
                        maintenance_actions,
                        technician_name,
                        maintenance_cost,
                        maintenance_status,
                        performance_observation,
                        recorded_by
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    installation_id,
                    maintenance_type,
                    maintenance_date,
                    next_maintenance_date,
                    issue_description or None,
                    maintenance_actions or None,
                    technician_name,
                    maintenance_cost,
                    maintenance_status,
                    performance_observation or None,
                    recorded_by
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "solar_maintenance",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Solar maintenance record saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Solar maintenance registration failed"
        )

        error_message = (
            "Unable to save the maintenance record. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "maintenance.html",
        projects=projects,
        installations=installations,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 20. SOLAR MAINTENANCE HISTORY
# -----------------------------------------

@app.route("/solarflow/maintenance/history")
def maintenance_history():

    connection = None
    cursor = None

    maintenance_records = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                sm.maintenance_id,
                sm.project_id,
                sp.project_name,
                sp.district,
                sm.installation_id,
                sm.maintenance_type,
                sm.maintenance_date,
                sm.next_maintenance_date,
                sm.technician_name,
                sm.maintenance_cost,
                sm.maintenance_status,
                sm.issue_description,
                sm.maintenance_actions,
                sm.performance_observation,
                sm.recorded_by,
                sm.recorded_at
            FROM solar_maintenance sm
            INNER JOIN solar_projects sp
                ON sm.project_id = sp.project_id
            INNER JOIN solar_installations si
                ON sm.installation_id = si.installation_id
            ORDER BY
                sm.maintenance_date DESC,
                sm.maintenance_id DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        maintenance_records = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve solar maintenance history"
        )

        error_message = (
            "Unable to load maintenance history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "maintenance_history.html",
        maintenance_records=maintenance_records,
        error_message=error_message
    )


# -----------------------------------------
# 21. DOCUMENT MANAGEMENT
# -----------------------------------------

@app.route(
    "/solarflow/<int:project_id>/documents",
    methods=["GET", "POST"]
)
def project_documents(project_id):

    success_message = None
    error_message = None

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT project_id, project_name
            FROM solar_projects
            WHERE project_id = %s;
        """, (project_id,))

        project_row = cursor.fetchone()

        if not project_row:
            return "Solar project not found.", 404

        project = {
            "project_id": project_row[0],
            "project_name": project_row[1]
        }

        if request.method == "POST":

            document_type = request.form.get(
                "document_type", ""
            ).strip()

            uploaded_file = request.files.get(
                "document_file"
            )

            allowed_document_types = [
                "Land Ownership",
                "Identity Proof",
                "Project Proposal",
                "Technical Report",
                "Other"
            ]

            if document_type not in allowed_document_types:

                error_message = "Select a valid document type."

            elif (
                not uploaded_file
                or uploaded_file.filename == ""
            ):

                error_message = "Please select a document."

            elif not allowed_file(uploaded_file.filename):

                error_message = (
                    "Only PDF, JPG, JPEG and PNG files are allowed."
                )

            else:

                original_filename = secure_filename(
                    uploaded_file.filename
                )

                if not original_filename:

                    error_message = "Invalid filename."

                else:

                    unique_filename = (
                        uuid.uuid4().hex
                        + "_"
                        + original_filename
                    )

                    saved_path = UPLOAD_FOLDER / unique_filename

                    database_path = "uploads/" + unique_filename

                    try:

                        uploaded_file.save(saved_path)

                        cursor.execute("""
                            INSERT INTO project_documents (
                                project_id,
                                document_name,
                                document_type,
                                file_path
                            )
                            VALUES (%s, %s, %s, %s);
                        """, (
                            project_id,
                            original_filename[:200],
                            document_type,
                            database_path
                        ))

                        connection.commit()

                        return redirect(
                            url_for(
                                "project_documents",
                                project_id=project_id,
                                uploaded="1"
                            )
                        )

                    except Exception:

                        connection.rollback()

                        if saved_path.exists():
                            saved_path.unlink()

                        app.logger.exception(
                            "Document upload failed"
                        )

                        error_message = "Document could not be saved."

        cursor.execute("""
            SELECT
                document_id,
                document_name,
                document_type,
                verification_status,
                reviewer_name,
                verification_remarks,
                uploaded_at
            FROM project_documents
            WHERE project_id = %s
            ORDER BY uploaded_at DESC;
        """, (project_id,))

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        documents = [
            dict(zip(columns, row))
            for row in rows
        ]

        if request.args.get("uploaded") == "1":

            success_message = "Document uploaded successfully!"

        return render_template(
            "documents.html",
            project=project,
            documents=documents,
            success_message=success_message,
            error_message=error_message
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# -----------------------------------------
# 22. DOCUMENT VERIFICATION
# -----------------------------------------

@app.route(
    "/documents/<int:document_id>/review",
    methods=["POST"]
)
def review_document(document_id):

    status = request.form.get(
        "verification_status", ""
    ).strip()

    reviewer_name = request.form.get(
        "reviewer_name", ""
    ).strip()

    remarks = request.form.get(
        "verification_remarks", ""
    ).strip()

    allowed_statuses = ["Verified", "Rejected"]

    if status not in allowed_statuses or not reviewer_name:
        return "Invalid review information.", 400

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE project_documents
            SET
                verification_status = %s,
                reviewer_name = %s,
                verification_remarks = %s,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE document_id = %s
            RETURNING project_id;
        """, (
            status,
            reviewer_name,
            remarks,
            document_id
        ))

        result = cursor.fetchone()

        if not result:

            connection.rollback()
            return "Document not found.", 404

        connection.commit()

        return redirect(
            url_for(
                "project_documents",
                project_id=result[0],
                reviewed="1"
            )
        )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception("Document review failed")

        return "Could not update document status.", 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# -----------------------------------------
# 23. SOLAR PERFORMANCE MONITORING
# -----------------------------------------

@app.route(
    "/solarflow/performance-monitoring",
    methods=["GET", "POST"]
)
def performance_monitoring():

    connection = None
    cursor = None

    projects = []
    installations = []

    success_message = None
    error_message = None

    allowed_statuses = [
        "Normal",
        "Underperforming",
        "Critical",
        "Needs Review"
    ]

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                project_id,
                project_name,
                district
            FROM solar_projects
            ORDER BY created_at DESC;
        """)

        project_rows = cursor.fetchall()

        projects = [
            {
                "project_id": row[0],
                "project_name": row[1],
                "district": row[2]
            }
            for row in project_rows
        ]

        cursor.execute("""
            SELECT
                installation_id,
                project_id,
                installation_status,
                installed_capacity_mw
            FROM solar_installations
            ORDER BY created_at DESC;
        """)

        installation_rows = cursor.fetchall()

        installations = [
            {
                "installation_id": row[0],
                "project_id": row[1],
                "installation_status": row[2],
                "installed_capacity_mw": row[3]
            }
            for row in installation_rows
        ]

        if request.method == "POST":

            try:

                project_id = int(
                    request.form.get("project_id", "")
                )

                installation_id = int(
                    request.form.get("installation_id", "")
                )

                monitoring_date = date.fromisoformat(
                    request.form.get(
                        "monitoring_date", ""
                    ).strip()
                )

                energy_generated = Decimal(
                    request.form.get(
                        "energy_generated_mwh", ""
                    ).strip()
                )

                expected_generation = Decimal(
                    request.form.get(
                        "expected_generation_mwh", ""
                    ).strip()
                )

                performance_ratio = Decimal(
                    request.form.get(
                        "performance_ratio", ""
                    ).strip()
                )

                plant_availability = Decimal(
                    request.form.get(
                        "plant_availability", ""
                    ).strip()
                )

            except (ValueError, InvalidOperation):

                project_id = None
                installation_id = None
                monitoring_date = None
                energy_generated = None
                expected_generation = None
                performance_ratio = None
                plant_availability = None

            monitoring_status = request.form.get(
                "monitoring_status", ""
            ).strip()

            performance_remarks = request.form.get(
                "performance_remarks", ""
            ).strip()

            recorded_by = request.form.get(
                "recorded_by", ""
            ).strip()

            valid_project_ids = [
                project["project_id"]
                for project in projects
            ]

            matching_installations = [
                installation
                for installation in installations
                if (
                    installation["installation_id"]
                    == installation_id
                    and installation["project_id"]
                    == project_id
                )
            ]

            numeric_values = [
                energy_generated,
                expected_generation,
                performance_ratio,
                plant_availability
            ]

            valid_numbers = all(
                value is not None and value.is_finite()
                for value in numeric_values
            )

            if valid_numbers:

                valid_numbers = (
                    energy_generated >= 0
                    and expected_generation > 0
                    and performance_ratio >= 0
                    and plant_availability >= 0
                    and plant_availability <= 100
                )

            valid_inputs = all([
                project_id in valid_project_ids
                    if project_id is not None else False,

                bool(matching_installations),

                monitoring_date is not None,

                valid_numbers,

                monitoring_status in allowed_statuses,

                bool(recorded_by)
            ])

            if not valid_inputs:

                error_message = (
                    "Please enter valid performance monitoring "
                    "details. Check the project, installation, "
                    "generation values, availability and status."
                )

            else:

                cursor.execute("""
                    INSERT INTO solar_performance_monitoring (
                        project_id,
                        installation_id,
                        monitoring_date,
                        energy_generated_mwh,
                        expected_generation_mwh,
                        performance_ratio,
                        plant_availability,
                        monitoring_status,
                        performance_remarks,
                        recorded_by
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s
                    );
                """, (
                    project_id,
                    installation_id,
                    monitoring_date,
                    energy_generated,
                    expected_generation,
                    performance_ratio,
                    plant_availability,
                    monitoring_status,
                    performance_remarks or None,
                    recorded_by
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "performance_monitoring",
                        saved="1"
                    )
                )

        if request.args.get("saved") == "1":

            success_message = (
                "Solar performance monitoring record "
                "saved successfully!"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Solar performance monitoring failed"
        )

        error_message = (
            "Unable to save the performance monitoring record. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "performance_monitoring.html",
        projects=projects,
        installations=installations,
        success_message=success_message,
        error_message=error_message
    )


# -----------------------------------------
# 24. SOLAR PERFORMANCE MONITORING HISTORY
# -----------------------------------------

@app.route("/solarflow/performance-monitoring/history")
def performance_monitoring_history():

    connection = None
    cursor = None

    monitoring_records = []
    error_message = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                spm.monitoring_id,
                spm.project_id,
                sp.project_name,
                sp.district,
                spm.installation_id,
                spm.monitoring_date,
                spm.energy_generated_mwh,
                spm.expected_generation_mwh,
                spm.performance_ratio,
                spm.plant_availability,
                spm.monitoring_status,
                spm.performance_remarks,
                spm.recorded_by,
                spm.recorded_at
            FROM solar_performance_monitoring spm
            INNER JOIN solar_projects sp
                ON spm.project_id = sp.project_id
            INNER JOIN solar_installations si
                ON spm.installation_id = si.installation_id
                AND spm.project_id = si.project_id
            ORDER BY
                spm.monitoring_date DESC,
                spm.recorded_at DESC;
        """)

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        monitoring_records = [
            dict(zip(columns, row))
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Could not retrieve solar performance monitoring history"
        )

        error_message = (
            "Unable to load performance monitoring history. "
            "Please check the server log."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "performance_history.html",
        monitoring_records=monitoring_records,
        error_message=error_message
    )


# -----------------------------------------
# 25. DATABASE CONNECTION TEST
# -----------------------------------------

@app.route("/db-test")
def database_test():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT current_database();")

        result = cursor.fetchone()

        return {
            "status": "connected",
            "database": result[0]
        }

    except Exception as error:

        app.logger.exception("Database connection failed")

        return {
            "status": "error",
            "message": str(error)
        }, 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# -----------------------------------------
# 26. SOLAR IMPACT INTELLIGENCE
# -----------------------------------------

@app.route("/solar-impact", strict_slashes=False)
def solar_impact():

    study_regions = [
        {
            "name": "Telangana",
            "location": "Hyderabad",
            "latitude": 17.3850,
            "longitude": 78.4867,
            "focus": "Solar infrastructure and land-use research",
            "description": (
                "Regional study area for examining solar "
                "infrastructure development and environmental factors."
            ),
            "reference_type": "City reference point"
        },
        {
            "name": "Tamil Nadu",
            "location": "Chennai",
            "latitude": 13.0827,
            "longitude": 80.2707,
            "focus": "Solar infrastructure and environmental research",
            "description": (
                "Regional study area for examining solar "
                "development and environmental conditions."
            ),
            "reference_type": "City reference point"
        }
    ]

    research_layers = [
        {
            "name": "Solar Infrastructure",
            "status": "Planned",
            "description": "Mapping and analysis of solar project locations."
        },
        {
            "name": "Land Use and Land Cover",
            "status": "Planned",
            "description": "Study of land-use patterns and changes."
        },
        {
            "name": "Vegetation Monitoring",
            "status": "Planned",
            "description": "Vegetation assessment using Earth observation data."
        },
        {
            "name": "Environmental Assessment",
            "status": "Planned",
            "description": "Research into potential environmental impacts."
        }
    ]

    # Fetch SolarFlow project records.

    projects = []
    project_error = None

    try:

        projects = get_projects()

    except Exception:

        app.logger.exception(
            "Solar Impact could not retrieve SolarFlow projects"
        )

        project_error = (
            "SolarFlow project records are temporarily unavailable."
        )

    # Fetch regional solar statistics.

    regional_statistics = []
    connection = None
    cursor = None
    statistics_error = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                state,
                report_date,
                ground_mounted_mw,
                rooftop_mw,
                hybrid_solar_mw,
                off_grid_mw,
                solar_total_mw,
                source_name
            FROM regional_solar_statistics
            ORDER BY state;
        """)

        rows = cursor.fetchall()

        regional_statistics = [
            {
                "state": row[0],
                "report_date": row[1],
                "ground_mounted_mw": row[2],
                "rooftop_mw": row[3],
                "hybrid_solar_mw": row[4],
                "off_grid_mw": row[5],
                "solar_total_mw": row[6],
                "source_name": row[7]
            }
            for row in rows
        ]

    except Exception:

        app.logger.exception(
            "Solar Impact could not retrieve regional statistics"
        )

        statistics_error = (
            "Regional solar statistics are temporarily unavailable."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "solar_impact.html",
        study_regions=study_regions,
        research_layers=research_layers,
        regional_statistics=regional_statistics,
        projects=projects,
        project_error=project_error,
        statistics_error=statistics_error
    )


# -----------------------------------------
# 27. RESEARCH LOCATIONS
# -----------------------------------------

@app.route("/research-locations")
def research_locations():

    # City-level research reference points.
    # These are NOT verified solar plant coordinates.

    study_locations = [
        {
            "name": "Hyderabad",
            "state": "Telangana",
            "latitude": 17.3850,
            "longitude": 78.4867,
            "reference_type": "City reference point",
            "research_focus": (
                "Solar infrastructure, regional development "
                "and land-use research"
            ),
            "description": (
                "Regional reference area for studying solar "
                "infrastructure development and environmental factors."
            )
        },
        {
            "name": "Chennai",
            "state": "Tamil Nadu",
            "latitude": 13.0827,
            "longitude": 80.2707,
            "reference_type": "City reference point",
            "research_focus": (
                "Solar infrastructure and environmental research"
            ),
            "description": (
                "Regional reference area for studying solar "
                "development and environmental conditions."
            )
        }
    ]

    # Retrieve actual project records registered through SolarFlow.

    projects = []
    error_message = None

    try:

        projects = get_projects()

    except Exception:

        app.logger.exception(
            "Could not retrieve research location project records"
        )

        error_message = (
            "Registered project records are temporarily unavailable."
        )

    return render_template(
        "research_locations.html",
        study_locations=study_locations,
        projects=projects,
        error_message=error_message
    )


# -----------------------------------------
# 28. ENVIRONMENTAL STUDIES
# -----------------------------------------

@app.route("/environmental-studies")
def environmental_studies():

    study_areas = [
        {
            "name": "Land Use and Land Cover",
            "description": "Research into land-cover categories and regional land-use patterns.",
            "objective": "Understand land-use characteristics in selected study areas.",
            "status": "Planned"
        },
        {
            "name": "Vegetation Monitoring",
            "description": "Study vegetation patterns using Earth observation imagery.",
            "objective": "Explore vegetation indicators such as NDVI.",
            "status": "Planned"
        },
        {
            "name": "Environmental Assessment",
            "description": "Research potential environmental considerations associated with solar infrastructure.",
            "objective": "Identify environmental indicators for further investigation.",
            "status": "Planned"
        },
        {
            "name": "Terrain Analysis",
            "description": "Explore elevation and terrain characteristics using digital elevation models.",
            "objective": "Understand terrain conditions within selected regions.",
            "status": "Planned"
        }
    ]

    return render_template(
        "environmental_studies.html",
        study_areas=study_areas
    )


# -----------------------------------------
# ----------------------------------------
# 29. SATELLITE IMAGERY EXPLORER
# ----------------------------------------

@app.route("/satellite-map")
def satellite_map():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                study_id,
                study_name,
                state,
                district,
                latitude,
                longitude,
                area_km2,
                satellite,
                product_level,
                product_identifier,
                observation_date,
                sensing_time,
                data_source,
                ndvi_formula,
                research_notes
            FROM ndvi_studies
            WHERE study_name = %s
            ORDER BY observation_date DESC
            LIMIT 1
        """, ("Mahabubnagar Rural",))

        study = cursor.fetchone()

        study_location = None
        ndvi_readings = []

        if study:
            study_location = {
                "study_id": study[0],
                "name": study[1],
                "state": study[2],
                "district": study[3],
                "latitude": float(study[4]),
                "longitude": float(study[5]),
                "area_km2": float(study[6]),
                "satellite": study[7],
                "product_level": study[8],
                "product_identifier": study[9],
                "observation_date": study[10],
                "sensing_time": study[11],
                "data_source": study[12],
                "ndvi_formula": study[13],
                "research_notes": study[14]
            }

            cursor.execute("""
                SELECT ndvi_value, frequency, observation_type
                FROM ndvi_histogram_observations
                WHERE study_id = %s
                ORDER BY ndvi_value
            """, (study[0],))

            readings = cursor.fetchall()

            ndvi_readings = [
                {
                    "ndvi_value": float(row[0]),
                    "frequency": row[1],
                    "observation_type": row[2]
                }
                for row in readings
            ]

        return render_template(
            "satellite_map.html",
            study_location=study_location,
            ndvi_readings=ndvi_readings
        )

    except Exception:
        app.logger.exception("Satellite imagery database loading failed")
        raise

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# 30. SOLAR INFRASTRUCTURE SITES API
# -----------------------------------------

@app.route("/api/solar-infrastructure-sites")
def solar_infrastructure_sites_api():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                site_id,
                site_name,
                operator_name,
                state,
                district,
                locality,
                technology_type,
                capacity_mw,
                operational_status,
                commissioned_date,
                latitude,
                longitude,
                source_name,
                source_url,
                verified_on,
                notes,
                created_at
            FROM solar_infrastructure_sites
            ORDER BY site_name;
        """)

        rows = cursor.fetchall()
        sites = []

        for row in rows:

            sites.append({
                "site_id": row[0],
                "site_name": row[1],
                "operator_name": row[2],
                "state": row[3],
                "district": row[4],
                "locality": row[5],
                "technology_type": row[6],
                "capacity_mw": float(row[7]) if row[7] is not None else None,
                "operational_status": row[8],
                "commissioned_date": row[9].isoformat() if row[9] else None,
                "latitude": float(row[10]) if row[10] is not None else None,
                "longitude": float(row[11]) if row[11] is not None else None,
                "source_name": row[12],
                "source_url": row[13],
                "verified_on": row[14].isoformat() if row[14] else None,
                "notes": row[15],
                "created_at": row[16].isoformat() if row[16] else None
            })

        return {
            "status": "success",
            "count": len(sites),
            "sites": sites
        }

    except Exception:

        app.logger.exception("Solar infrastructure API error")

        return {
            "status": "error",
            "message": "Unable to load infrastructure site records."
        }, 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# -----------------------------------------
# 31. RUN APPLICATION
# -----------------------------------------

if __name__ == "__main__":

    app.run(debug=True)
