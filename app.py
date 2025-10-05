from flask import Flask, render_template, request, redirect, url_for, flash
import pymysql
import os
from werkzeug.utils import secure_filename
import uuid

app = Flask(__name__)
app.secret_key = 'replace-this-with-a-random-secret'

# Configuration
BASE_DIR = app.root_path
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='mysqlicsb@123',
        db='cse_magazine',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/events')
def events():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT event_id, event_name, event_date, description, coordinator, photos FROM events")
            events = cur.fetchall()
    finally:
        conn.close()
    return render_template('events.html', events=events)

@app.route('/event/<int:event_id>')
def event_detail(event_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM events WHERE event_id = %s", (event_id,))
            r = cur.fetchone()
    finally:
        conn.close()

    if not r:
        return "Event not found", 404

    photos = r.get('photos') or ''
    r['photos'] = [p for p in photos.split(',') if p] if photos else []

    return render_template('event_detail.html', event=r)

@app.route('/add_event', methods=['GET', 'POST'])
def add_event():
    if request.method == 'POST':
        event_name = request.form.get('event_name', '').strip()
        event_date = request.form.get('event_date') or None
        description = request.form.get('description', '').strip()
        coordinator = request.form.get('coordinator', '').strip() or None

        # Save uploaded files
        saved_files = []
        files = request.files.getlist('photos')
        for file in files:
            if file and file.filename:
                if allowed_file(file.filename):
                    original = secure_filename(file.filename)
                    unique_name = f"{uuid.uuid4().hex}_{original}"
                    save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                    file.save(save_path)
                    saved_files.append(unique_name)
                else:
                    flash(f"File not allowed: {file.filename}")
        photos_field = ','.join(saved_files) if saved_files else None

        # Insert into DB
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO events (event_name, event_date, description, coordinator, photos)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (event_name, event_date, description, coordinator, photos_field)
                )
                conn.commit()
        finally:
            conn.close()

        return redirect(url_for('events'))

    return render_template('add_event.html')

@app.route('/event/<int:event_id>/edit', methods=['GET', 'POST'])
def edit_event(event_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Fetch existing event
            cur.execute("SELECT * FROM events WHERE event_id = %s", (event_id,))
            event = cur.fetchone()
            if not event:
                return "Event not found", 404

        if request.method == 'POST':
            # Get form data
            event_name = request.form.get('event_name', '').strip()
            event_date = request.form.get('event_date') or None
            description = request.form.get('description', '').strip()
            coordinator = request.form.get('coordinator', '').strip() or None

            # Handle uploaded photos
            saved_files = []
            files = request.files.getlist('photos')
            for file in files:
                if file and file.filename:
                    if allowed_file(file.filename):
                        original = secure_filename(file.filename)
                        unique_name = f"{uuid.uuid4().hex}_{original}"
                        save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                        file.save(save_path)
                        saved_files.append(unique_name)

            # Merge old photos with new uploads
            old_photos = event.get('photos') or ''
            photos_field = ','.join(saved_files + old_photos.split(',')) if saved_files else old_photos

            # Update DB
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE events 
                    SET event_name=%s, event_date=%s, description=%s, coordinator=%s, photos=%s
                    WHERE event_id=%s
                """, (event_name, event_date, description, coordinator, photos_field, event_id))
                conn.commit()

            flash(f"Event '{event_name}' updated successfully!")
            return redirect(url_for('events'))
    finally:
        conn.close()

    return render_template('edit_event.html', event=event)


@app.route('/event/<int:event_id>/delete')
def delete_event(event_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Delete child rows first
            cur.execute("DELETE FROM event_photos WHERE event_id = %s", (event_id,))
            # Then delete the event
            cur.execute("DELETE FROM events WHERE event_id = %s", (event_id,))
            conn.commit()
    finally:
        conn.close()
    flash(f"Event {event_id} deleted successfully.")
    return redirect(url_for('events'))

@app.route('/event/<int:event_id>/delete_photo/<filename>', methods=['POST'])
def delete_photo(event_id, filename):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch event details
    cursor.execute('SELECT * FROM events WHERE event_id = %s', (event_id,))
    event = cursor.fetchone()

    # If the cursor returns tuples, columns aren’t labeled — we fetch column names from the cursor
    columns = [desc[0] for desc in cursor.description]
    event_dict = dict(zip(columns, event)) if event else None

    if event_dict:
        photos_str = event_dict['photos'] if 'photos' in event_dict else ''

        if photos_str:
            photos = [p.strip() for p in photos_str.split(',') if p.strip()]
            updated_photos = [p for p in photos if p != filename]

            # Delete actual image file from disk
            file_path = os.path.join(app.static_folder, 'uploads', filename)
            if os.path.exists(file_path):
                os.remove(file_path)

            # Update DB with remaining photos
            cursor.execute('UPDATE events SET photos = %s WHERE event_id = %s', (','.join(updated_photos), event_id))
            conn.commit()

    cursor.close()
    conn.close()

    return redirect(url_for('event_detail', event_id=event_id))



if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True)
