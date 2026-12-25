# Run CareerLens locally

Requires Docker Desktop with its Linux engine running. Open PowerShell in the project root (the folder containing compose.yaml).

## Start
In this project, run:
```powershell
Set-Location 'C:\Users\KIIT\CareerLens-AI-LLM-Powered-Career-Intelligence-Recommendation'
docker compose --env-file .env.example up -d --build
```

Wait for the build, then open http://127.0.0.1:3000 in a browser.
Repeat the build command after frontend changes. The current UI is a foundation page without career modules.

API docs: http://127.0.0.1:8000/docs
Readiness: http://127.0.0.1:8000/health/ready

## Check and stop
Run these separately as needed:

```powershell
docker compose --env-file .env.example ps
docker compose --env-file .env.example logs --tail=100 web api
docker compose --env-file .env.example down
```

Use ps to check service status and logs if a service fails to start. The down command stops the services and preserves named volumes.

This uses example settings for local testing. For environment setup, database migrations and seed data, see README.md.
Keep database credentials consistent with the existing volume across runs.
