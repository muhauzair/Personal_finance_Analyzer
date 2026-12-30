import hashlib
import secrets



def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def authenticate(sql, fields, register):
    email = fields["Email"].strip().casefold()
    password = fields["Password"]
    if register:
        name, username = fields["FullName"].strip(), fields["UserName"].strip()
        if not name or not username or "@" not in email or len(name) > 80:
            raise ValueError("Check your name, username and email.")
        if len(password) < 8 or password != fields["ConfirmPassword"]:
            raise ValueError("Use at least eight characters and match both passwords.")
        salt = secrets.token_bytes(16)
        result = sql.execute(
                "INSERT INTO users(full_name,username,email,salt,password_hash) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
                (name, username, email, salt, digest(password, salt))
            ).fetchone()
        if not result:
            raise ValueError("That email or username is already registered.") from None
        return result['id']
    user = sql.execute("SELECT * FROM users WHERE lower(email)=lower(%s)", (email,)).fetchone()
    if not user or not secrets.compare_digest(user["password_hash"], digest(password, user["salt"])):
        raise ValueError("Incorrect email or password.")
    return user["id"]
