# SmartSpend email verification on Railway

This package updates the Railway Fix version. Keep your existing Railway project, Supabase tables, domain, and the three existing service variables. No SQL migration is needed.

## Before updating GitHub

1. Sign up at https://www.brevo.com/ and enable transactional sending. In Settings > Senders, Domains, IPs > Senders, add SmartSpend as the name and verify an address you control. Authenticate your own domain if available.
2. In Settings > SMTP & API > API Keys & MCP generate an API key for SmartSpend with permission to send transactional emails. Copy it privately. An SMTP password is a different credential.
3. In the existing Railway service's Variables tab add BREVO_API_KEY and BREVO_SENDER_EMAIL. Use the exact verified address. Keep SUPABASE_POOLER_URI, SUPABASE_DB_PASSWORD and SESSION_SECRET unchanged. Apply pending changes.
4. Extract the package. If your live site uses the previous Railway Fix unchanged, upload the extracted contents to the root of the same GitHub repository and commit to the connected branch. If you made other changes, merge only these six files with your changes first.

   - app.py
   - verification.py
   - requirements.txt
   - database/accounts.py
   - templates/signup.html
   - templates/verify.html

5. Wait for the new commit to be Active in Railway. Use a single replica with the supplied single-worker Dockerfile. No extra build command is needed.

## Live test

Open the site in a private browser window and sign up with an unused email you control. Check spam as well as the inbox. Before verification no account should exist in smartspend.users. Try a wrong code once, then enter the correct six digits in the original browser. You should reach the dashboard. Sign out and sign back in with your password. Existing users continue to log in normally.

## Limits and troubleshooting

Codes expire in 10 minutes, allow five attempts, and can be resent after 60 seconds. A successful resend replaces the previous code. There are limits of five requests per email, ten per browser session and 60 total per hour. These limits and pending signups are held in process memory. A restart, worker replacement or redeployment requires affected users to start signup again. For multiple workers, move pending verification and counters to a shared store. For a larger public service, add bot protection and persistent abuse controls.

No plaintext signup password or code is saved to the database or session cookie. The provider receives the recipient address and code to send the message. Never put your API key in the repository, chat or screenshots.

Missing credentials or provider failures block new registrations. Check Railway deploy logs for missing variable names or the provider HTTP status. Check Brevo transactional logs for delivery, rejection and quota status. Provider acceptance does not guarantee inbox delivery. If necessary, roll back to your previous GitHub commit, bearing in mind that the previous version allows unverified signups.
