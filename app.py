# app.py
# This is the main backend file for the therapist application,
# using the Flask framework. It handles all the routing, data
# storage (in-memory for this example), and business logic.

from flask import Flask, render_template, request, redirect, url_for, send_file
import csv
from io import StringIO
import datetime

# Create the Flask application instance.
app = Flask(__name__)

# --- In-Memory Data Storage ---
# For simplicity, we'll store patient and session data in lists.
# In a production application, you would use a database (like SQLite, PostgreSQL, etc.).
patients = []
sessions = []
patient_id_counter = 1
session_id_counter = 1

# --- Routes for the Web Application ---

@app.route('/')
def index():
    """
    Renders the main patient list page.
    The template receives the patients list and the full sessions list
    to allow for proper rendering and calculations.
    """
    return render_template('index.html', patients=patients, sessions=sessions)

@app.route('/add_patient', methods=['GET', 'POST'])
def add_patient():
    """
    Handles both the display of the 'Add New Patient' form (GET)
    and the processing of the form data (POST).
    """
    if request.method == 'POST':
        global patient_id_counter
        # Get data from the form
        name = request.form.get('name')
        dob_str = request.form.get('dob')
        gender = request.form.get('gender')
        contact = request.form.get('contact')
        initial_note = request.form.get('initial_note')
        referred_by = request.form.get('referred_by')

        # Mandatory field validation
        if not name:
            # Simple error handling for mandatory field
            return "Patient name is mandatory.", 400

        # Convert DOB string to a date object for easy calculations later
        dob = datetime.datetime.strptime(dob_str, '%Y-%m-%d').date() if dob_str else None

        # Create a new patient dictionary and add it to the list
        new_patient = {
            'id': patient_id_counter,
            'name': name,
            'dob': dob,
            'gender': gender,
            'contact': contact,
            'initial_note': initial_note,
            'referred_by': referred_by,
            'last_session_date': None,
            'last_session_primary_diagnosis': None # To store for the main page display
        }
        patients.append(new_patient)
        patient_id_counter += 1
        # Redirect to the main page after adding a new patient
        return redirect(url_for('index'))
    
    # If it's a GET request, just show the form
    return render_template('add_patient.html')

@app.route('/add_session/<int:patient_id>', methods=['GET', 'POST'])
def add_session(patient_id):
    """
    Handles adding a new session for a specific patient.
    The patient ID is passed in the URL.
    """
    # Find the patient by their ID
    patient = next((p for p in patients if p['id'] == patient_id), None)
    if not patient:
        return "Patient not found.", 404

    if request.method == 'POST':
        global session_id_counter
        # Get data from the form
        primary_diagnosis = request.form.get('primary_diagnosis')
        secondary_diagnosis = request.form.get('secondary_diagnosis')
        tertiary_diagnosis = request.form.get('tertiary_diagnosis')
        assessment_done = request.form.get('assessment_done')
        therapy_given = request.form.get('therapy_given')
        progress_note = request.form.get('progress_note')

        # Mandatory field validation
        if not primary_diagnosis:
            return "Primary diagnosis is mandatory.", 400

        # Create a new session dictionary
        new_session = {
            'id': session_id_counter,
            'patient_id': patient_id,
            'primary_diagnosis': primary_diagnosis,
            'secondary_diagnosis': secondary_diagnosis,
            'tertiary_diagnosis': tertiary_diagnosis,
            'assessment_done': assessment_done,
            'therapy_given': therapy_given,
            'progress_note': progress_note,
            'date': datetime.datetime.now().date()
        }
        sessions.append(new_session)
        session_id_counter += 1
        
        # Update the patient's last session date and diagnosis for the main list
        patient['last_session_date'] = new_session['date']
        patient['last_session_primary_diagnosis'] = new_session['primary_diagnosis']
        
        # Redirect to the main page after adding the session
        return redirect(url_for('index'))
    
    # If it's a GET request, show the form with the patient's name
    return render_template('add_session.html', patient=patient)

def calculate_age(dob, today):
    """
    Helper function to calculate age in years.
    """
    if not dob:
        return None
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

@app.route('/export_excel')
def export_excel():
    """
    Exports all patient and last session data to a CSV file.
    The file is generated in-memory and sent to the user as an attachment.
    """
    # Create an in-memory file-like object
    output = StringIO()
    writer = csv.writer(output)

    # Write the header row for the CSV file
    header = ['Patient ID', 'Name', 'DOB', 'Gender', 'Contact', 'Initial Note', 'Referred By', 'Last Session Date', 'Age at Last Session', 'Last Session Primary Diagnosis']
    writer.writerow(header)

    today = datetime.date.today()
    for p in patients:
        age_at_last_session = None
        
        if p['last_session_date'] and p['dob']:
            age_at_last_session = calculate_age(p['dob'], p['last_session_date'])
        
        # Build a row for each patient with their details and last session info
        row = [
            p['id'],
            p['name'],
            p['dob'],
            p['gender'],
            p['contact'],
            p['initial_note'],
            p['referred_by'],
            p['last_session_date'],
            age_at_last_session,
            p['last_session_primary_diagnosis']
        ]
        writer.writerow(row)

    # Move the cursor to the beginning of the in-memory file
    output.seek(0)
    # Send the file to the user
    return send_file(StringIO(output.getvalue()),
                     mimetype='text/csv',
                     as_attachment=True,
                     download_name='patient_report.csv')

if __name__ == '__main__':
    # Run the Flask app in debug mode. Remove debug=True for production.
    app.run(debug=True)
