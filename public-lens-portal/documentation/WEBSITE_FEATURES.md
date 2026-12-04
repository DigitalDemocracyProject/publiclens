# PublicLens Portal – Website Features

**Project:** `public-lens-portal` (Angular 19)  
**UI brand name in header:** AlignwithMe  
**Analysis date:** Based on source code under `src/app/`  
**Scope:** Frontend only — features listed below are those implemented (or partially implemented) in this Angular application.

---

## 1. Feature status legend

| Status | Meaning |
|--------|---------|
| **Implemented** | End-to-end UI flow exists and is wired to real behaviour or a live API call |
| **Partial** | UI and/or service code exists, but data is demo/static, route is unused, or wiring is incomplete |
| **Not implemented** | No working frontend for this capability |

---

## 2. User roles and permissions

| Role / identity | Status | Details |
|-----------------|--------|---------|
| Anonymous survey respondent | **Implemented** | User can take a survey without Cognito login; identity stored as cookie `anonymous-user-id` |
| Email-identified respondent | **Implemented** | User selects “Email” on the survey form and submits a validated email as `userId` (not Cognito auth) |
| Cognito signed-in user | **Partial** | Sign In / Sign Out via AWS Cognito Hosted UI; email shown in header. **No route guards, no role claims, no permission checks** on any page |
| Admin / publisher / analyst roles | **Not implemented** | No role model, no RBAC, no admin-only routes or UI |

**Conclusion:** The portal does **not** implement multi-role authorization. Cognito login is optional UI chrome; survey and results pages are publicly reachable.

---

## 3. Authentication and registration

| Feature | Status | Implementation notes |
|---------|--------|----------------------|
| Sign In (Cognito Hosted UI) | **Implemented** | `AuthService.login()` redirects to Cognito `/login` (authorization code + `openid email phone`) |
| OAuth callback / token exchange | **Implemented** | `AppComponent.ngOnInit` → `AuthService.handleAuthCallback()` exchanges `?code=` for tokens via `POST https://{domain}/oauth2/token` |
| Token storage | **Implemented** | `id_token`, `access_token`, `refresh_token` in `localStorage` |
| Display signed-in email | **Implemented** | Header shows `AuthService.getEmail()` from JWT payload |
| Sign Out | **Implemented** | Clears `localStorage`, redirects to Cognito `/logout` |
| Registration UI in Angular | **Not implemented** | No local register page; registration (if enabled) is on Cognito Hosted UI |
| Route guards / HTTP auth interceptor | **Not implemented** | No `CanActivate` guards; survey API calls do not attach Bearer tokens |
| Refresh-token renewal | **Not implemented** | Refresh token is stored but never used |
| Amplify Gen2 config file | **Partial** | `src/amplify_outputs.json` present; runtime auth uses hardcoded values in `AuthService` (file is **not imported** by app code) |
| Historical auth guard stub | **Not implemented** | No guards under active `src/`; only a past stub in `.history` that always returned `true` |

**Cognito settings (from `AuthService` — runtime source of truth):**

- Domain: `eu-north-1bk9yvbyg5.auth.eu-north-1.amazoncognito.com`
- Client ID: `53h7c1lf326qo9t0u1ebv7v3mk`
- Redirect URI: `http://localhost:4200/home`
- Scopes: `openid email phone`

**Config drift:** `amplify_outputs.json` lists client id `553h7c1lf326qo9t0u1ebv7v3mk` and scopes including `profile` (not `phone`). Prefer `AuthService` values for behaviour documentation.

---

## 4. Navigation and shell

| Feature | Status | Details |
|---------|--------|---------|
| Global header | **Implemented** | `AppComponent` — logo “AlignwithMe”, mobile nav toggle |
| Primary nav links | **Implemented** | `/home`, `/surveys`, `/result` |
| Sign In / Sign Out controls | **Implemented** | Header right side |
| Link to `/summary` | **Not implemented** | Route exists but is **not** in the header menu |
| Dashboard shell / sidebar | **Not implemented** | Landing page only; no authenticated dashboard layout |

---

## 5. Home / landing

| Feature | Status | Component |
|---------|--------|-----------|
| Marketing landing | **Implemented** | `HomeComponent` (`/home`) |
| CTA: Go to Surveys | **Implemented** | `routerLink="/surveys"` |
| CTA: See Results | **Implemented** | `routerLink="/result"` |
| Feature cards (Take survey / See results / Compare) | **Implemented** | Static content only |

There is **no** authenticated dashboard with KPIs, task lists, or survey management widgets.

---

## 6. Survey participation and response submission

| Feature | Status | Details |
|---------|--------|---------|
| Load survey definition from API | **Implemented** | `FormDataService.getFormData()` → `GET http://localhost:8080/api/v1/survey/68e14b2cc5cf813189b25c86` |
| Dynamic reactive form | **Implemented** | `SurveyFormComponent` builds controls from API demographics + questions |
| Question types | **Implemented** | `radio`, `text`, `dropdown`, `checkbox` |
| Demographics UX | **Implemented** | Dedicated sections for age group, gender, district autocomplete (25 Sri Lankan districts) |
| Progress indicator | **Implemented** | `% complete` bar |
| Client-side validation | **Implemented** | Required fields, email format, at-least-one checkbox, district must match canonical list; scroll to first error |
| Anonymous identity | **Implemented** | Cookie via `CookieService` (`anonymous-user-id`, 365 days) |
| Email identity (form field) | **Implemented** | Required when user type = `Email` |
| Submit responses | **Implemented** | `POST http://localhost:8080/api/v1/user-response` with `UserResponseInfo` payload |
| Success page | **Implemented** | `SuccessComponent` (`/success`) → Back to home |
| Submit error handling | **Implemented** | `console.error` + `alert('There was an error submitting the survey!')` |
| Survey listing / multi-survey selection | **Not implemented** | Single hardcoded survey ID |
| Preview / draft / save-and-resume | **Not implemented** | — |
| Attach Cognito user as respondent | **Not implemented** | Logged-in Cognito email is not auto-filled into the survey |

**Related unused code:**

- `UserIdentifierService` — UUID cookie/localStorage helper; **not used** by `SurveyFormComponent`
- `src/assets/questions.json` / `question-format.json` — static samples; **runtime form loads from API**, not these files

---

## 7. Survey creation and management

| Feature | Status | Notes |
|---------|--------|-------|
| Create survey | **Not implemented** | No publisher UI |
| Edit / publish / close survey | **Not implemented** | — |
| Question builder | **Not implemented** | — |
| Survey list admin | **Not implemented** | — |

Survey definitions are assumed to come from the backend (`public-lens-service`). The portal only **consumes** one fixed survey ID.

---

## 8. Viewing survey responses / results

| Feature | Status | Component / route |
|---------|--------|-------------------|
| Results page with Chart.js bar charts | **Partial** | `ResultComponent` (`/result`) — UI + dimension selector **implemented**; chart data is **hardcoded demo aggregates** (comment in code: replace with API) |
| Break down by voting / age / district | **Partial** | Dimension toggles work against demo datasets only |
| Summary stats page | **Partial** | `SummaryComponent` (`/summary`) — static hardcoded percentages; **not linked in nav** |
| Crosstab analysis tables (analytics API) | **Partial** | `AnalysisViewerComponent` + `SurveyService` call `GET http://localhost:8000/api/v1/survey-analyzer/analyze` — **component is not registered in any route or feature module used by bootstrap** |
| View individual response records | **Not implemented** | — |
| Export / download responses | **Not implemented** | — |

---

## 9. Data visualization and charts

| Feature | Status | Details |
|---------|--------|---------|
| Stacked/grouped bar charts (Chart.js) | **Partial** | Used in `ResultComponent` for two opinion questions (`q5`, `q6`) with demo `%` data |
| Live analytics crosstabs | **Partial** | Implemented in orphaned `AnalysisViewerComponent` |
| Compare “your answers vs public” | **Not implemented** | Mentioned on landing copy only |

**Note:** `chart.js` is imported by `ResultComponent` and appears in `package-lock.json`; it is **not** listed in `package.json` dependencies (fragile dependency declaration).

---

## 10. User management and profile

| Feature | Status | Notes |
|---------|--------|-------|
| Profile page | **Not implemented** | — |
| Edit profile / preferences | **Not implemented** | — |
| User list / admin user management | **Not implemented** | — |
| Header display of Cognito email | **Implemented** | Read-only |

---

## 11. API integrations (frontend → backends)

| Service | Base / endpoint | Used by | Status |
|---------|-----------------|---------|--------|
| Survey backend | `GET /api/v1/survey/{id}` | `FormDataService` | **Implemented** (hardcoded id `68e14b2cc5cf813189b25c86`) |
| Survey backend | `POST /api/v1/user-response` | `FormDataService` | **Implemented** |
| Analytics backend | `GET /api/v1/survey-analyzer/analyze` | `SurveyService` → `AnalysisViewerComponent` | **Partial** (client exists; UI not routed) |
| AWS Cognito Hosted UI | login / logout / token | `AuthService` | **Implemented** |

Environment files `src/environments/environment.ts` and `environment.prod.ts` are **empty**; URLs are hardcoded in services.

---

## 12. Forms and validation (summary)

Implemented in `SurveyFormComponent`:

- Reactive Forms (`FormGroup` / `FormArray` / `FormControl`)
- Angular Material: `mat-form-field`, `mat-input`, `mat-select`, `mat-autocomplete`, etc.
- Validators: `required`, `email`, custom `atLeastOneSelected`, custom `slDistrictFromListValidator`
- UX: invalid section highlighting, error messages after submit attempt, scroll-into-view

---

## 13. Angular architecture inventory

### Routes (`app-routing.module.ts` / `main.ts` `provideRouter`)

| Path | Component | In header nav? |
|------|-----------|----------------|
| `''` → `/home` | redirect | — |
| `/home` | `HomeComponent` | Yes |
| `/surveys` | `SurveyFormComponent` | Yes |
| `/success` | `SuccessComponent` | No (post-submit only) |
| `/result` | `ResultComponent` | Yes |
| `/summary` | `SummaryComponent` | No |

### Modules

- `AppModule` — imports Core / Features / Shared (`bootstrap: []`; unused — app boots via standalone `AppComponent` in `main.ts`)
- `AppServerModule` — SSR path; manually bootstraps `AppComponent`
- `FeaturesModule` — HomeModule, SurveyModule, declares Result + Summary
- `HomeModule`, `SurveyModule`, `CoreModule` (empty), `SharedModule` (re-exports models/enums)

### Empty / unfinished folders (no component files)

- `features/home/components/hero-section/`
- `features/home/components/how-it-works/`
- `features/survey/data/`

### Key services

| Service | Role |
|---------|------|
| `AuthService` | Cognito OAuth |
| `FormDataService` | Survey load + response submit |
| `CookieService` | Anonymous user cookie |
| `SurveyService` | Analytics analyze API |
| `UserIdentifierService` | Unused UUID helper |

### Models / enums

- `SurveyInfo`, `QuestionInfo`, `AnswerInfo`, `DemographicInfo`, `UserResponseInfo`
- `AnswerType` (`demographic` \| `survey`)
- `CrosstabResult`, `TableResult`, `TableData` (analytics)

### Guards / interceptors

- **None**

---

## 14. Explicitly not present (despite product naming)

The following are **not** implemented in this Angular frontend and should not be assumed from the product name “Survey Publishing”:

- Survey authoring / publishing workflow
- Role-based dashboards
- Response inbox or moderation
- Live “compare your answers” experience
- Production environment configuration via `environment*.ts`
- Protected APIs using the stored Cognito access token

---

## 15. Quick feature matrix

| Area | Implemented | Partial | Not implemented |
|------|-------------|---------|-----------------|
| Public landing | ✓ | | |
| Cognito sign-in/out | ✓ | refresh / guards | registration page |
| Take & submit survey | ✓ | | multi-survey, resume |
| Results charts | | ✓ demo data | live API wiring |
| Summary page | | ✓ static | nav link, API |
| Analysis crosstabs | | ✓ orphaned component | route integration |
| Survey creation | | | ✓ |
| User/profile management | | header email only | full profile |
| Roles / permissions | | | ✓ |
