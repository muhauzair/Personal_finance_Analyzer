# SmartSpend | Supabase PostgreSQL edition

## Windows setup

1. Extract the whole ZIP. Install Python 3.11 or 3.12 if needed.
2. In your Supabase project click Connect, choose Session pooler, then copy the PostgreSQL URI on port 5432. Leave the password placeholder in that URI. No need to rerun database/schema.sql if the smartspend schema already has all seven tables.
3. Double-click Run.bat. The first launch creates .venv and installs psycopg from requirements.txt. Allow time for installation.
4. Paste the URI in the terminal and press Enter. At the next prompt enter your project database password and press Enter. Nothing appears while you type. Use the original password, including any special characters. Keep it private. The app reads the credentials into memory on each launch.
5. Wait for the seven-table confirmation. Open http://127.0.0.1:8000 and sign up for a SmartSpend account with a separate password. Keep the terminal open. Stop with Ctrl+C.
6. Add one expense. Check Table Editor under smartspend → transactions, or run database/verify.sql in the Supabase SQL Editor. Restart the app and sign in again to see the saved record.

If you prefer a terminal, open the SmartSpend folder and run these commands.

    py -m pip install -r requirements.txt
    py app.py

On macOS or Linux use python3 inside a virtual environment.

## How the project works

The website runs on your own machine. The Python backend connects to the remote database over TLS. It requires internet access. Existing local SQLite data is not migrated. The application uses the original SmartSpend login in smartspend.users. It does not create Supabase Auth users. Leave RLS enabled and keep this schema private. Do not send your database password to classmates, include it in your submission or enter it on the SmartSpend sign-up page.

This is a local classroom app using a privileged database connection. Keep the app bound to loopback. Use a dedicated least-privilege backend role and review account permissions before deploying publicly. The repository reloads a user's records into the DSA structures and rewrites the affected module in a transaction. Use small classroom datasets.

| Location | Purpose |
| --- | --- |
| app.py | Local HTTP routes and sessions |
| database/connection.py | Session pooler settings, startup check and transactions |
| database/accounts.py | Account registration and login |
| database/repository.py | PostgreSQL queries and DSA persistence |
| database/schema.sql | Setup for a fresh project only |
| actions.py, finance.py, views.py | Form actions, finance logic and HTML |
| dsa/ | Data structures and algorithms |
| templates/ and Static/ | HTML, styles and images |
| docs/Checklist.md | Manual module checks |

Run py -m unittest discover -v for offline regression tests. Only the tests use a temporary SQLite adapter. They do not access your Supabase account. The startup check reads your live schema without adding sample data.

If setup fails, check that the project is running and that you copied the Session pooler URI from the same project as the seven tables. Use the database password, not an API key or your dashboard sign-in password. If port 8000 is busy, close the previous SmartSpend terminal and retry.
