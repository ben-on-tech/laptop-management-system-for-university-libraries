from flask import Flask, render_template, request, redirect, url_for, flash
from config import Config
from models import db, Student 
import os
import barcode
from barcode.writer import ImageWriter
from flask import send_from_directory
import hashlib
from sqlalchemy import or_ # 🟢 NEW IMPORT for combined search

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Create DB tables if they don't exist
with app.app_context():
    db.create_all()

UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join('static', 'barcodes'), exist_ok=True)

# Helper function to serve uploaded files (necessary for displaying images in scan.html)
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    # Context variables for the template
    message = request.args.get('message')
    error_message = request.args.get('error_message')
    search_result = None
    search_input = request.args.get('search_input')

    if request.method == 'POST':
        action = request.args.get('action')

        if action == 'add':
            # --- LOGIC FOR ADDING A NEW PC ---
            try:
                student_id = request.form['student_id']
                laptop_serial = request.form['laptop_serial']
                pc_model = request.form['pc_model'] # ✅ PC Model added
                
                # Check for required files
                if 'student_photo' not in request.files or 'laptop_photo' not in request.files:
                    raise Exception("Missing one or more required photo files.")
                    
                student_photo = request.files['student_photo']
                laptop_photo = request.files['laptop_photo']
                
    
                # Save photos
                student_photo.save(os.path.join(UPLOAD_FOLDER, student_photo.filename))
                laptop_photo.save(os.path.join(UPLOAD_FOLDER, laptop_photo.filename))
                
    
                # Create unique barcode and save
                unique_code = hashlib.sha256(f"{student_id}{laptop_serial}".encode()).hexdigest()[:10]
                barcode_code = barcode.get('code128', unique_code, writer=ImageWriter())
                sanitized_student_id = student_id.replace('/', '-')
                barcode_path = os.path.join('static', 'barcodes', f'{ sanitized_student_id}.png')
                barcode_code.write(barcode_path, options={"write_text": False})
    
                # Add to DB
                student = Student(
                    student_id=student_id,
                    student_photo=student_photo.filename,
                    laptop_serial=laptop_serial,
                    pc_model=pc_model, # ✅ Save PC Model
                    laptop_photo=laptop_photo.filename,
                    unique_barcode=unique_code
                )
                db.session.add(student)
                db.session.commit()
    
                return redirect(url_for('admin', message="PC record added successfully!"))
            
            except Exception as e:
                db.session.rollback()
                return redirect(url_for('admin', error_message=f"Error adding PC: {e}"))

        elif action == 'search':
            # --- LOGIC FOR SEARCHING A PC BY SERIAL OR ID ---
            serial_to_search = request.form.get('serial_to_search')
            id_to_search = request.form.get('id_to_search')

            # Determine which input was provided and search on both fields
            if serial_to_search or id_to_search:
                search_input = serial_to_search if serial_to_search else id_to_search
                
                # Query using OR to check both laptop_serial and student_id
                search_result = Student.query.filter(
                    or_(
                        Student.laptop_serial == search_input,
                        Student.student_id == search_input
                    )
                ).first()
                
                # Render the template with the search result
                return render_template('admin.html', 
                                       search_result=search_result, 
                                       search_input=search_input)
            else:
                return redirect(url_for('admin', error_message="Please enter a serial number or student ID to search."))

        elif action == 'flag':
            # --- LOGIC FOR FLAGGING A PC AS STOLEN ---
            serial_to_flag = request.form.get('serial_to_flag')
            if serial_to_flag:
                student_record = Student.query.filter_by(laptop_serial=serial_to_flag).first()
                if student_record:
                    student_record.status = 'stolen'
                    db.session.commit()
                    return redirect(url_for('admin', message=f"PC with serial {serial_to_flag} successfully flagged as STOLEN!"))
                else:
                    return redirect(url_for('admin', error_message=f"Could not flag PC. Serial {serial_to_flag} not found."))
            else:
                return redirect(url_for('admin', error_message="Invalid request to flag PC."))
        elif action == 'unflag':
            # --- LOGIC FOR FLAGGING A PC AS STOLEN ---
            serial_to_unflag = request.form.get('serial_to_unflag')
            if serial_to_unflag:
                student_record = Student.query.filter_by(laptop_serial=serial_to_unflag).first()
                if student_record:
                    student_record.status = 'normal'
                    db.session.commit()
                    return redirect(url_for('admin', message=f"PC with serial {serial_to_unflag} successfully flagged as FOUND!"))
                else:
                    return redirect(url_for('admin', error_message=f"Could not unflag PC. Serial {serial_to_unflag} not found."))
            else:
                return redirect(url_for('admin', error_message="Invalid request to flag PC."))
    # GET request logic (handles initial load and redirects after POST/search)
    if search_input:
        search_result = Student.query.filter(
            or_(
                Student.laptop_serial == search_input,
                Student.student_id == search_input
            )
        ).first()


    return render_template('admin.html', 
                           message=message, 
                           error_message=error_message, 
                           search_result=search_result,
                           search_input=search_input) # Pass search context to render on reload

@app.route('/scan', methods=['GET', 'POST'])
def scan():
    if request.method == 'POST':
        barcode_input = request.form['barcode']
        return redirect(url_for('scan', barcode=barcode_input))

    # GET request
    barcode_input = request.args.get('barcode')
    student_info = None
    alert = None
    if barcode_input:
        student_info = Student.query.filter_by(unique_barcode=barcode_input).first()
        if student_info and student_info.status == 'stolen':
            alert = "ALERT! Laptop reported stolen!"

    return render_template('scan.html', student=student_info, alert=alert)

# This is often needed if you have a separate login/home route
if __name__ == '__main__':
    app.run(debug=True)