# Host the Spot-On classroom demo on Render

This deployment serves React and FastAPI from one HTTPS origin and uses Render PostgreSQL. Classroom mode restricts access to invited email addresses and uses synthetic journal data. Choose Google sign-in for a college demonstration. Google verifies the user's email, so no email sender domain is needed. An optional Resend configuration enables password accounts with emailed verification and reset codes.

## Deploy the application

1. Push the Spot-On repository to a GitHub repository you control. The project already has local Git history. Keep `.env` and provider credentials out of version control.
2. Open Render, choose **New → Blueprint**, and connect the repository containing `render.yaml`.
3. Set `SPOT_ON_CLASSROOM_EMAILS` to a comma-separated list of the email addresses allowed to sign in. Include your own and the teacher's if they will sign in independently. The Blueprint creates PostgreSQL and supplies its internal connection string.
4. Create the Blueprint and copy the web service's HTTPS URL. On the first boot the Docker container runs Alembic and then starts the service. The sign-in page shows a setup message until an authentication method is configured.

For a new empty GitHub repository, run these commands in the Spot-On folder after replacing the example URL with your repository URL.

```powershell
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPOSITORY.git
git push -u origin main
```

The supplied Blueprint selects free web and PostgreSQL plans. Render's free web service can spin down after 15 minutes of inactivity, and free PostgreSQL expires after 30 days. Time the deployment around your demonstration and check the current limits before provisioning. [Render free plans](https://render.com/docs/free)

## Option A · Google sign-in

1. In Google Cloud, configure the **Google Auth Platform** branding and audience for your college demo. Choose the audience that includes your intended reviewers. In an external test project, enter them as test users where applicable. Spot-On applies its own invite list even when Google grants consent.
2. Create an OAuth client of type **Web application**. Under **Authorized redirect URIs**, add your exact Render service URL followed by `/api/v1/auth/google/callback`. For example, use `https://spot-on-classroom.onrender.com/api/v1/auth/google/callback` if that is the assigned URL.
3. In the Render web service's **Environment** settings, enter `SPOT_ON_GOOGLE_CLIENT_ID` and `SPOT_ON_GOOGLE_CLIENT_SECRET`. Save and redeploy. Render generates `SPOT_ON_OAUTH_SESSION_SECRET` from the Blueprint.
4. Visit the Render URL, choose **Sign in → Continue with Google**, and select an invited Google account. Successful first-time sign-in creates the Spot-On account and opens onboarding.

Spot-On requests only the `openid email` scopes. It checks the verified email and uses Google's stable account subject to find returning users. Existing email-and-password accounts stay separate. [Google OpenID Connect setup](https://developers.google.com/identity/openid-connect/openid-connect) · [Google OAuth audience](https://support.google.com/cloud/answer/15549945)

### Open the sample demo to any Google account

Use this option for a shareable college demonstration. Visitors sign in from **Continue with Google** and save three period starts. **Forecast** shows the next-start estimate and date window automatically. In **Log**, they can add another start, record when it ends, or edit an existing record. **Forecast**, **Calendar**, and **Insights** use the same log. **Care** offers sample guidance.

Dates stay in memory and clear on refresh or sign-out. To keep them on your device, choose **Download period log** in **Log**. Use **Restore a downloaded log** on the empty Forecast screen to continue. Spot-On reads the file locally. Invite-only classroom journals save editable records across visits.

1. In **Google Auth Platform → Audience**, use **External** and choose **Publish app** to make the OAuth client available to Google accounts generally. With identity-only scopes, Google also documents a test-list exception. Use the publishing status and branding controls in Google's console for your project. [Google OAuth audience](https://support.google.com/cloud/answer/15549945)
2. In the OAuth client's **Authorized redirect URIs**, add your exact Render URL followed by `/api/v1/auth/google/callback`. Keep the same client and redirect URI if your Render URL stays the same.
3. In **Render → spot-on-classroom → Environment**, set `SPOT_ON_PUBLIC_DEMO_ENABLED=true`. Enter `SPOT_ON_GOOGLE_CLIENT_ID` and `SPOT_ON_GOOGLE_CLIENT_SECRET` together, then save and redeploy. Until both credentials are set, the site shows a sign-in setup message. Set the flag to `false` to use the invite-only classroom configuration.
4. When the deployment is **Live**, open the site in a private window and test **Continue with Google** with an address outside the classroom list.

## Option B · Email and password

1. In Resend, verify a domain or subdomain you control with its DNS records. Use a sending-only key and leave tracking off for transactional mail.
2. In Render, add `SPOT_ON_RESEND_API_KEY` and `SPOT_ON_MAIL_FROM`. The sender must use your verified domain, such as `Spot-On <account@mail.example.com>`.
3. Redeploy. Invited users can now create a password account, copy the code from their inbox, and verify using the code and their registration password. A fresh verification code can be requested by submitting the registration form again. Recovery codes use the same provider.

Google and Resend can both be configured. Real account email contains the verification or recovery code and the login-related instructions. [Resend domain setup](https://resend.com/docs/dashboard/domains/introduction)

## Demonstrate a prediction

During onboarding, open **Add up to three earlier periods** and enter two or three synthetic starts. End dates can be left blank. Keep **Track without cycle estimates** unchecked. In **Home**, inspect the estimated start, date window, and explanation. Two starts provide one completed interval. Three starts provide two. Both cases are labeled limited history.

Try the calendar, check-ins, care, insights, and privacy controls after onboarding. The free classroom Blueprint does not run a reminder worker. The local Compose demo still lets you simulate delivery with the fake mailbox. Hosted reminder email requires a separately reviewed and approved delivery setup. Use only synthetic health records on this classroom deployment.

## Before the presentation

Confirm both the lecturer and student email addresses are invited. Test sign-in on the deployed URL, record three starts, and check that the account survives a web-service restart. Open `/api/v1/health/ready` if the app fails to start, and use Render logs to check migrations. A custom domain uses its exact HTTPS origin in `SPOT_ON_APP_ORIGIN` and the corresponding Google redirect URI.

Render secrets belong in its dashboard. The GitHub repository connection, cloud account setup, sender-domain DNS, and any billing choices require the project owner's access.
