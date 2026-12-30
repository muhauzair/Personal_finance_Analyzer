# SmartSpend for Railway
For an existing deployment, follow [OTP_SETUP.md](OTP_SETUP.md) before uploading. Signup requires a verified Brevo sender and API key.

1. Extract the archive and upload the contents to a new private GitHub repository. Dockerfile, app.py, requirements.txt and the four folders belong at the repository root.
2. At https://railway.com/new choose Deploy from GitHub repo and connect that repository.
3. Open the service, choose Variables and add each value separately. Keep credentials out of the repository and screenshots.
   * SUPABASE_POOLER_URI — the unchanged Session pooler URI from Supabase Connect, including the password placeholder. Use port 5432.
   * SUPABASE_DB_PASSWORD — the actual database password without brackets or URL encoding.
   * SESSION_SECRET — a random secret. Generate it on Windows with the command below. Keep the same value across deployments to preserve valid login cookies.

       py -c "import secrets; print(secrets.token_hex(32))"

4. Apply staged changes with Deploy. Railway should detect Dockerfile. No custom build or start command is needed. Use one replica. The existing Supabase smartspend schema is required. No new database is needed.
5. Open Settings > Networking > Generate Domain. Use the generated HTTPS address. Sign in with your SmartSpend account and check transaction history to confirm the cloud connection.

If the login page opens but sign-in fails, check the service logs and the two Supabase settings. Limited Trial workspaces can have outbound network restrictions. Check the plan usage dashboard before a classroom demo.

The site and its registration page are public when a domain is generated. Use fictional data only. Restrict registration and database privileges and add rate limits before handling real data.
