# Supabase authorization for local CareerLens

CareerLens can use Supabase Auth as its OIDC identity provider. The API validates the OIDC authorization-code flow and owns the CareerLens session. Supabase's publishable key is used only by the local `/oauth/consent` sign-in page; never put a Supabase secret/service-role key in the browser configuration.

## Supabase project setup

1. In the existing Supabase project, open **Authentication → OAuth Server** and enable the OAuth 2.1 server.
2. Set its authorization path to `/oauth/consent`. Under **Authentication → URL Configuration**, set the Site URL to `http://localhost:3000`. Add `http://localhost:3000/oauth/consent**` to allowed redirect URLs. The trailing `**` is needed because Google, Microsoft, GitHub and email confirmation return to the consent page with an `?authorization_id=` query string.
3. Ensure the project signs OIDC ID tokens with an asymmetric key, **ES256** or **RS256**. CareerLens verifies them against the project's JWKS endpoint.
4. Under **Authentication → OAuth Apps**, register a confidential client named `CareerLens Local`, using `client_secret_basic`, with the exact redirect URI `http://localhost:3000/api/v1/auth/callback`. Save the client ID and client secret.
5. The project URL and publishable key are already set in this checkout's ignored root `.env`. If you use another checkout, copy them from the Supabase project settings (the legacy `anon` key is also public and usable here).
6. Under **Authentication → Sign In / Providers**, enable Google, Azure (Microsoft), and GitHub and enter each provider's OAuth credentials. Supabase displays the callback URL to register with each provider. The buttons on CareerLens become usable only for providers enabled here.

## Configure the local app

Set these values in the repository-root `.env`:

```dotenv
LOCAL_DEV_IDENTITY_ENABLED=false
APP_ORIGIN=http://localhost:3000
OIDC_ISSUER=https://YOUR_PROJECT_REF.supabase.co/auth/v1
OIDC_CLIENT_ID=the-confidential-client-id
OIDC_CLIENT_SECRET=the-confidential-client-secret
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

The issuer must exactly match the `issuer` returned by `https://YOUR_PROJECT_REF.supabase.co/auth/v1/.well-known/openid-configuration`. Keep the client secret only in `.env`; it is sent to the backend container, never the web client. The OAuth client ID and secret are the remaining required values before the CareerLens sign-in button becomes active. Google, Microsoft, and GitHub are optional until their provider credentials are entered in Supabase; email/password can be used to start once the OAuth Server client is configured.

Restart the app so Compose applies the settings:

```powershell
docker compose up --build -d --wait
```

Then open `http://localhost:3000/sign-in`. The first sign-in can create a Supabase account; if email confirmation is enabled, follow the confirmation link and return to the authorization page. Approve CareerLens on the consent screen. The API then creates its own HTTP-only session cookie.

To sign out, open **Settings** and choose **Sign out**. This ends the CareerLens session and the Supabase session in that browser.

This setup is for loopback development. Use a separate OAuth client, HTTPS callback, and reviewed deployment secrets for any hosted environment.
