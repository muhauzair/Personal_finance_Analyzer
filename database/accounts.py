import hashlib
import secrets
from email_validator import validate_email, EmailNotValidError


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def prepare_signup(sql, fields):
    try:
        email = validate_email(fields["Email"].strip(), check_deliverability=False,
                               allow_smtputf8=False).ascii_email.lower()
    except EmailNotValidError:
        raise ValueError("Enter a valid email address.") from None
    password = fields["Password"]
    name, username = fields["FullName"].strip(), fields["UserName"].strip()
    if not name or not username or max(len(name),len(username)) > 80:
        raise ValueError("Check your name and username.")
    if len(password) < 8 or password != fields["ConfirmPassword"]:
        raise ValueError("Use at least eight characters and match both passwords.")
    if sql.execute("SELECT 1 FROM users WHERE lower(email)=lower(%s) OR lower(username)=lower(%s)",
                   (email,username)).fetchone():
        raise ValueError("Email or username unavailable. Try signing in.")
    salt = secrets.token_bytes(16)
    return (name, username, email, salt, digest(password, salt))


def create_verified(sql, account):
    row = sql.execute(
        "INSERT INTO users(full_name,username,email,salt,password_hash) "
        "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id", account
    ).fetchone()
    if not row:
        raise ValueError("Email or username unavailable. Please start again.")
    return row["id"]


def authenticate(sql, fields):
    email = fields["Email"].strip().casefold()
    user = sql.execute("SELECT * FROM users WHERE lower(email)=lower(%s)", (email,)).fetchone()
    if not user or not secrets.compare_digest(user["password_hash"], digest(fields["Password"], user["salt"])):
        raise ValueError("Incorrect email or password.")
    return user["id"]
