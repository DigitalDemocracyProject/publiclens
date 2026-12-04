# PublicLens Portal – User Workflows

This document describes **actual user journeys** inferred from Angular implementation (`public-lens-portal`).  
Because the app has **no role-based routes**, journeys are organized by **identity mode** rather than admin/publisher roles.

---

## Actor overview

| Actor | How identity is established | What they can do in this app |
|-------|-----------------------------|------------------------------|
| **Guest (anonymous site visitor)** | No Cognito session | Browse home, take survey anonymously, view demo results |
| **Email-identified respondent** | Email entered on survey form only | Same as guest; responses keyed by email string |
| **Cognito signed-in user** | AWS Cognito Hosted UI OAuth | Same page access as guest; header shows email; **no extra permissions** |

There is **no** implemented “admin”, “publisher”, or “analyst” journey in the frontend.

---

## 1. Guest / anonymous — browse and take survey

### Starting point

User opens the site (typically `http://localhost:4200/`).

### Pages visited

1. `/` → redirect → `/home` (`HomeComponent`)
2. Optional: `/result` (`ResultComponent`) from CTA or header
3. `/surveys` (`SurveyFormComponent`)
4. `/success` (`SuccessComponent`) after successful submit
5. Back to `/home`

### User actions

| Step | Action | UI / component |
|------|--------|----------------|
| 1 | Land on home; read value proposition | `HomeComponent` |
| 2 | Click **Go to Surveys** or header **Surveys** | Navigate to `/surveys` |
| 3 | Wait for survey JSON to load | `FormDataService.getFormData()` |
| 4 | Select **Anonymous** under User Type | `userType = 'ANONYMOUS'` |
| 5 | Answer demographics (age, gender, district autocomplete, other fields) | Reactive form under `demographics` |
| 6 | Answer opinion questions | Reactive form under `questions` |
| 7 | Optionally watch progress bar | `progressPercent` |
| 8 | Click **Submit** | `submitForm()` |

### API requests

| When | Method | Endpoint | Body / notes |
|------|--------|----------|--------------|
| Enter `/surveys` | `GET` | `http://localhost:8080/api/v1/survey/68e14b2cc5cf813189b25c86` | Survey definition |
| Valid submit | `POST` | `http://localhost:8080/api/v1/user-response` | `UserResponseInfo`: `surveyId`, `userId` (cookie id), `demographics[]`, `userAnswers[]` |

### Success scenario

1. Form validates.
2. If no cookie `anonymous-user-id`, generate id and set cookie for 365 days (`CookieService`).
3. POST succeeds.
4. Router navigates to `/success`.
5. User clicks **Back to home** → `/home`.

### Failure scenarios

| Failure | Behaviour |
|---------|-----------|
| Survey GET fails | Form does not render (`*ngIf="formData"`); no dedicated error UI |
| Validation fails | Fields marked invalid; scroll to first invalid control; stay on `/surveys` |
| POST fails | Browser `alert('There was an error submitting the survey!')`; stay on form |
| Invalid district text | Custom `districtInvalid` error until user picks a valid SL district |

### Logout

Not applicable for anonymous guests (no Cognito session). Cookie identity remains until cleared/expired.

---

## 2. Email-identified respondent — take survey with email

Same as guest workflow, with these differences:

### User actions (delta)

| Step | Action |
|------|--------|
| 4a | Select **Email** instead of Anonymous |
| 4b | Enter email in Material email field |
| Submit | `userId` in payload = typed email (not Cognito token subject) |

### Validation

- `userEmail`: `Validators.required` + `Validators.email` when type is Email
- Missing/invalid email blocks submit and scrolls to `#field-userEmail`

### Important distinction

Choosing Email on the form is **not** Cognito authentication. It only sets the response `userId` string. The user can still be Cognito-logged-out.

---

## 3. Cognito signed-in user — authentication journey

### Starting point

Any public page with header (**Sign In** visible when `!auth.isLoggedIn()`).

### Happy path

| Step | Action | System behaviour |
|------|--------|------------------|
| 1 | Click **Sign In** | `AuthService.login()` → full-page redirect to Cognito Hosted UI |
| 2 | Authenticate / register on Cognito | External AWS Cognito UI (scopes: `openid email phone`) |
| 3 | Cognito redirects to `http://localhost:4200/home?code=...` | Browser returns to Angular |
| 4 | `AppComponent.ngOnInit` | Calls `AuthService.handleAuthCallback()` |
| 5 | Token exchange | `POST https://eu-north-1bk9yvbyg5.auth.eu-north-1.amazoncognito.com/oauth2/token` with `grant_type=authorization_code` |
| 6 | Persist tokens | `localStorage`: `id_token`, `access_token`, `refresh_token` |
| 7 | Navigate | `router.navigate(['/home'])` |
| 8 | Header updates | Shows email from ID token; **Sign Out** button |

### Failure scenarios

| Failure | Behaviour |
|---------|-----------|
| No `code` query param | Callback no-ops; user remains unauthenticated |
| Token exchange error | `console.error('Token exchange failed', err)`; no user-facing toast |
| SSR / non-browser | Auth methods return early (`isPlatformBrowser`) |
| Amplify vs AuthService client id mismatch | Runtime uses `AuthService` client id (`53h7…`); `amplify_outputs.json` has `553h7…` and is unused by code |

### What signed-in users can do next

Identical to guests:

- `/surveys` — take survey (still must pick Anonymous or Email on the form; Cognito email is **not** auto-applied)
- `/result` — view demo charts
- `/summary` — if navigated manually (not in menu)

**No** protected APIs are called with `Authorization: Bearer <access_token>`.

### Logout process

| Step | Action | System behaviour |
|------|--------|------------------|
| 1 | Click **Sign Out** | `AuthService.logout()` |
| 2 | Clear browser storage | `localStorage.clear()` |
| 3 | Cognito logout redirect | `https://{domain}/logout?client_id=...&logout_uri=http://localhost:4200/home` |
| 4 | Return to `/home` | Header shows **Sign In** again |

---

## 4. View survey results (any identity)

### Starting point

Home CTA **See Results**, or header **Results**.

### Pages visited

- `/result` (`ResultComponent`)

### User actions

1. Read intro explaining data is sample/demo.
2. For each of two questions, optionally change **Break down by**:
   - Voting behaviour
   - Age group
   - District
3. View Chart.js bar chart redrawn for the selected dimension.

### API requests

**None.** Datasets `q5Data` / `q6Data` are hardcoded in the component.

### Success / failure

- Charts render only in browser (`isPlatformBrowser`); destroyed on component destroy.
- No loading/error states for remote data (no remote call).

---

## 5. Summary page journey (manual URL only)

### Starting point

User navigates directly to `/summary` (not linked in header).

### Behaviour

- `SummaryComponent` shows three static percentage statements.
- No forms, no API, no navigation out except browser back / header links.

**Status:** Partial / placeholder content.

---

## 6. Analytics crosstab journey (not reachable in current routing)

Code exists for:

1. `SurveyService.getAnalysisResults()` → `GET http://localhost:8000/api/v1/survey-analyzer/analyze`
2. `AnalysisViewerComponent` renders crosstab HTML tables from `CrosstabResult[]`

**This journey is not available to end users** because the component is not declared in the active route table and is not linked from the shell. Documented here for completeness as **partial / unfinished integration**.

---

## 7. Journeys that do not exist (do not invent)

| Expected product journey | Frontend status |
|--------------------------|-----------------|
| Publisher creates a survey | Not implemented |
| Publisher publishes / closes survey | Not implemented |
| Admin manages users | Not implemented |
| Analyst opens live dashboard from Cognito role | Not implemented |
| Respondent compares personal answers to aggregate | Landing copy only; no flow |
| View raw submitted responses list | Not implemented |

---

## 8. End-to-end narrative (primary happy path)

```
Open site
  → /home (landing)
  → optional Sign In (Cognito) → back /home with email in header
  → /surveys
       GET survey definition
       fill Anonymous|Email + demographics + questions
       POST user-response
  → /success
  → /home
  → /result (demo charts)
  → optional Sign Out → Cognito logout → /home
```

This is the complete **implemented** website workflow available to users today.
