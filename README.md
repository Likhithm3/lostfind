# CampusFind — College Campus Lost & Found Community Portal

CampusFind is a Flask + SQLite web application for a **single college campus community**. Students can post lost or found items, search/filter reports, view details and contact the reporter. Reports can be marked as resolved.

## Features

- Responsive premium interface for desktop and mobile.
- Report a lost item or a found item.
- Search by item title, description, category or campus location.
- Filter by Lost/Found, category and report status.
- Optional item image upload (JPG, JPEG, PNG, WEBP; maximum 5 MB).
- Item detail page with reporter contact details.
- Mark an item report as resolved.
- SQLite database is created automatically on first run.
- Basic server-side validation, parameterized SQL queries, safe upload filenames and session-based CSRF checks.

## Requirements

- Windows 10/11, macOS or Linux.
- Python 3.10 or newer (Python 3.11/3.12 recommended).
- VS Code (recommended).
- Internet connection only for loading the Google Fonts used by the design; the application itself runs locally.

## Run on Windows with VS Code

1. Extract `CampusFind_Professional.zip` to a folder you can find, such as `Documents`.
2. Open VS Code.
3. Choose **File → Open Folder...** and select the extracted `CampusFind_Professional` folder.
4. Open **Terminal → New Terminal**.
5. Check Python is available:

   ```powershell
   python --version
   ```

6. Create a virtual environment:

   ```powershell
   python -m venv venv
   ```

7. Activate it:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use the Command Prompt terminal in VS Code and run:

   ```cmd
   venv\Scripts\activate.bat
   ```

   You can also install dependencies without activating the environment:

   ```powershell
   python -m pip install -r requirements.txt
   ```

8. Install project requirements:

   ```powershell
   python -m pip install -r requirements.txt
   ```

9. Create the first administrator account (one time) in a second VS Code terminal, with the virtual environment activated:

    ```powershell
    flask --app app create-admin
    ```

    Enter the administrator name, email and password when prompted. Admin accounts are created only from this terminal command; public registration always creates a student account.

10. Start the application in the first terminal:

    ```powershell
    python app.py
    ```

11. Open this address in Chrome/Edge:

    **http://127.0.0.1:5000**

12. Keep the VS Code terminal running while using the website. To stop the server, click the terminal and press `Ctrl + C`.

## Run on macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
flask --app app create-admin
python app.py
```

Enter the administrator details when prompted, then open http://127.0.0.1:5000.

## Project structure

```text
CampusFind_Professional/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── instance/
│   └── campusfind.db        # created automatically on first run
├── templates/
│   ├── auth.html
│   ├── admin.html
│   ├── base.html
│   ├── index.html
│   ├── report.html
│   ├── detail.html
│   └── error.html
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── app.js
    └── uploads/
        └── .gitkeep
```

## Suggested demo / testing checklist

1. Open the home page and confirm the statistics and item board load.
2. Select **Report an item** and publish a Lost item with a sample campus location.
3. Publish a Found item with a different category.
4. Search for a keyword and apply the Lost/Found and category filters.
5. Open a report and verify its details and contact link.
6. Mark a sample report as resolved and check that its status changes.
7. Upload a sample JPG/PNG image and confirm it appears on the item card and detail page.

Use fictional sample contact details when demonstrating the project publicly.

## Important scope and limitations

- This is a college-campus project/demo. It does not verify that a person is a student or restrict access to a particular college.
- Student accounts are self-registered; administrator accounts must be created from the terminal with `flask --app app create-admin`. There is no email verification or institutional identity verification. Do not use it to publish real sensitive personal data.
- Reporter contact details are visible on the report detail page. Use test details for demonstrations and obtain consent before publishing real details.
- Authentication and role checks are included for the demo. For real deployment, add college-approved identity verification, moderation, HTTPS, secure secret management, privacy controls and backups.
- Do not hand over an item based only on a claim. Ask the claimant to describe identifying details and follow campus security procedures.

## Troubleshooting

**`python` is not recognized**: Install Python from python.org, enable “Add Python to PATH” during setup, restart VS Code and run `python --version`.

**`ModuleNotFoundError: No module named 'flask'`**: In the VS Code terminal run `python -m pip install -r requirements.txt`.

**Port 5000 is already in use**: Stop the other Flask process or change the last line in `app.py` to `app.run(debug=True, port=5001)` and open http://127.0.0.1:5001.

**Image too large**: Upload an image under 5 MB in JPG, JPEG, PNG or WEBP format.

**Database reset for a fresh demo**: Stop the app, delete `instance/campusfind.db`, then run `python app.py` again. This deletes all reports in that local database.

## Academic submission note

Customize the college name, screenshots, sample data and report to match your institution's project requirements. Understand the code and be ready to explain the Flask routes, SQLite table, validation and user flow during your project demonstration.
