CSE Magazine - Fixed project (uploads + dynamic images)

What I changed:
- Replaced app.py with a robust version that handles multiple uploaded images, saves them into static/uploads,
  stores the filenames (comma-separated) into the `photos` column in the `events` table, and serves them via url_for('static', filename='uploads/<filename>').
- Added an optional 'Coordinator' input to add_event.html so coordinator can be saved/displayed.
- Fixed events.html to point to the correct static uploads path (removed an extra leading slash).
- Rewrote event_detail.html to dynamically render all photos uploaded for an event.

Database schema (MySQL) expected:
---------------------------
CREATE TABLE IF NOT EXISTS events (
  id INT AUTO_INCREMENT PRIMARY KEY,
  event_name VARCHAR(255) NOT NULL,
  event_date DATE,
  description TEXT,
  coordinator VARCHAR(255),
  photos TEXT
);

If you already have a table and it's missing the photos column, run:
ALTER TABLE events ADD COLUMN photos TEXT;

How to run locally:
---------------------------
1. Make sure you have Python, pip, and MySQL installed.
2. Create the database `cse_magazine` and the `events` table as shown above.
3. Update DB credentials in app.py (host/user/password) if needed.
4. From the project root (where app.py is), create a virtualenv and install dependencies:
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   pip install flask pymysql werkzeug
5. Run:
   python app.py
6. Open http://127.0.0.1:5000/add_event to add events (with photos).

Notes / Troubleshooting:
- Uploaded images are saved to static/uploads. You can open that folder to ensure files are there.
- In templates, images are referenced via url_for('static', filename='uploads/<filename>').
- If you get 404 for images, check that the filenames stored in the DB match files in static/uploads and that permissions are okay.
- If you want to use the event's DB id in file names, we can adjust the code to save files after inserting the event and updating the row — but UUID-prefixed filenames are simpler and collision-safe.
