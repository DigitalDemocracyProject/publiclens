# PublicLens Portal – Website Workflow Diagrams

Mermaid diagrams for the Angular frontend (`public-lens-portal`).  
Visual groups:

- **User actions** — purple-tinted nodes (`fill:#f3e8ff`)
- **Angular components / routes** — teal (`fill:#ccfbf1`)
- **Backend API** — amber (`fill:#fef3c7`)
- **External services** — blue (`fill:#dbeafe`)
- **Partial / unfinished** — dashed borders / grey (`fill:#f3f4f6`)

Render these in any Mermaid-compatible viewer (GitHub, VS Code Mermaid preview, etc.).

---

## 1. Overall website workflow

```mermaid
flowchart TB
  subgraph User["User actions"]
    U1[Open website]
    U2[Browse / navigate]
    U3[Optional: Sign In]
    U4[Take survey]
    U5[View results]
    U6[Optional: Sign Out]
  end

  subgraph Angular["Angular pages"]
    H["/home — HomeComponent"]
    S["/surveys — SurveyFormComponent"]
    OK["/success — SuccessComponent"]
    R["/result — ResultComponent"]
    SUM["/summary — SummaryComponent<br/>(not in nav)"]
  end

  subgraph API["Backend APIs"]
    GET["GET /api/v1/survey/{id}<br/>localhost:8080"]
    POST["POST /api/v1/user-response<br/>localhost:8080"]
  end

  subgraph Ext["External"]
    COG["AWS Cognito Hosted UI"]
  end

  subgraph Partial["Partial / unfinished"]
    AV["AnalysisViewerComponent<br/>(not routed)"]
    AN["GET /api/v1/survey-analyzer/analyze<br/>localhost:8000"]
  end

  U1 --> H
  U2 --> H
  U2 --> S
  U2 --> R
  U2 -.-> SUM
  U3 --> COG --> H
  U4 --> S
  S --> GET
  S --> POST
  POST --> OK
  OK --> H
  U5 --> R
  U6 --> COG
  AV -.-> AN

  classDef user fill:#f3e8ff,stroke:#7c3aed,color:#111
  classDef ang fill:#ccfbf1,stroke:#0f766e,color:#111
  classDef api fill:#fef3c7,stroke:#d97706,color:#111
  classDef ext fill:#dbeafe,stroke:#2563eb,color:#111
  classDef part fill:#f3f4f6,stroke:#6b7280,color:#111,stroke-dasharray: 5 5

  class U1,U2,U3,U4,U5,U6 user
  class H,S,OK,R,SUM ang
  class GET,POST,AN api
  class COG ext
  class AV,Partial part
```

---

## 2. Authentication workflow

```mermaid
sequenceDiagram
  actor User
  participant Header as AppComponent header
  participant Auth as AuthService
  participant Cognito as AWS Cognito Hosted UI
  participant Token as Cognito /oauth2/token
  participant LS as localStorage
  participant Home as /home HomeComponent

  User->>Header: Click Sign In
  Header->>Auth: login()
  Auth->>Cognito: Redirect /login?client_id&response_type=code&scope=openid+email+phone
  User->>Cognito: Authenticate (or register on Hosted UI)
  Cognito-->>Home: Redirect /home?code=...
  Home->>Auth: handleAuthCallback() via AppComponent.ngOnInit
  Auth->>Token: POST grant_type=authorization_code
  alt Success
    Token-->>Auth: id_token, access_token, refresh_token
    Auth->>LS: Store tokens
    Auth->>Home: router.navigate(['/home'])
    Header-->>User: Show email + Sign Out
  else Failure
    Token-->>Auth: Error
    Auth-->>User: console.error only
  end

  User->>Header: Click Sign Out
  Header->>Auth: logout()
  Auth->>LS: clear()
  Auth->>Cognito: /logout?logout_uri=/home
  Cognito-->>Home: Redirect
  Header-->>User: Show Sign In
```

```mermaid
flowchart LR
  subgraph User["User actions"]
    A[Sign In]
    B[Complete Cognito login]
    C[Use site]
    D[Sign Out]
  end

  subgraph Angular["Angular"]
    AS[AuthService]
    AC[AppComponent]
  end

  subgraph Ext["External"]
    HU[Cognito Hosted UI]
    TE[Token endpoint]
  end

  A --> AS --> HU
  B --> HU --> AC
  AC --> AS --> TE
  TE --> AS
  C --> AC
  D --> AS --> HU

  classDef user fill:#f3e8ff,stroke:#7c3aed
  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef ext fill:#dbeafe,stroke:#2563eb
  class A,B,C,D user
  class AS,AC ang
  class HU,TE ext
```

**Notes**

- No Angular route guards (`CanActivate` / `CanMatch`).
- Access token is **not** attached to survey API calls.
- Refresh token is stored but never renewed in code.

---

## 3. Main dashboard / landing workflow

There is **no** authenticated dashboard. The “main” experience after load is the landing page.

```mermaid
flowchart TD
  subgraph User["User actions"]
    L[Land on site]
    CTA1[Click Go to Surveys]
    CTA2[Click See Results]
    NAV[Use header: Home / Surveys / Results]
  end

  subgraph Angular["Angular"]
    RED["Route '' → redirectTo /home"]
    HOME["HomeComponent /home"]
    SUR["SurveyFormComponent /surveys"]
    RES["ResultComponent /result"]
  end

  L --> RED --> HOME
  CTA1 --> SUR
  CTA2 --> RES
  NAV --> HOME
  NAV --> SUR
  NAV --> RES

  classDef user fill:#f3e8ff,stroke:#7c3aed
  classDef ang fill:#ccfbf1,stroke:#0f766e
  class L,CTA1,CTA2,NAV user
  class RED,HOME,SUR,RES ang
```

---

## 4. Survey creation and management workflow

**Survey creation / management is not implemented in this frontend.**  
The portal only **loads one hardcoded survey** and accepts responses.

```mermaid
flowchart TB
  subgraph Planned["Not implemented in Angular portal"]
    P1[Create survey]
    P2[Edit questions]
    P3[Publish / close]
    P4[Manage survey list]
  end

  subgraph Actual["What exists today"]
    FDS["FormDataService"]
    HARD["Hardcoded survey id<br/>68e14b2cc5cf813189b25c86"]
    GET["GET localhost:8080/api/v1/survey/{id}"]
    FORM["SurveyFormComponent"]
  end

  P1 -.->|absent| P2
  P2 -.-> P3
  P3 -.-> P4

  HARD --> FDS --> GET --> FORM

  classDef part fill:#f3f4f6,stroke:#6b7280,stroke-dasharray: 5 5
  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef api fill:#fef3c7,stroke:#d97706
  class P1,P2,P3,P4,Planned part
  class FDS,FORM,HARD ang
  class GET api
```

---

## 5. Survey participation workflow

```mermaid
flowchart TD
  subgraph User["User actions"]
    U1[Open /surveys]
    U2[Choose Anonymous or Email]
    U3[Fill demographics + questions]
    U4[Click Submit]
    U5[See success / go home]
  end

  subgraph Angular["Angular components & services"]
    SFC[SurveyFormComponent]
    FDS[FormDataService]
    CS[CookieService]
    SUC[SuccessComponent]
  end

  subgraph API["Backend API — localhost:8080"]
    GET["GET /api/v1/survey/68e14b2cc5cf813189b25c86"]
    POST["POST /api/v1/user-response"]
  end

  U1 --> SFC
  SFC --> FDS --> GET
  GET -->|survey JSON| SFC
  U2 --> SFC
  U3 --> SFC
  U4 --> SFC
  SFC -->|invalid| SFC
  SFC -->|Anonymous| CS
  SFC -->|valid| FDS --> POST
  POST -->|200| SUC
  POST -->|error| SFC
  U5 --> SUC -->|Back to home| HOME["/home"]

  classDef user fill:#f3e8ff,stroke:#7c3aed
  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef api fill:#fef3c7,stroke:#d97706
  class U1,U2,U3,U4,U5 user
  class SFC,FDS,CS,SUC,HOME ang
  class GET,POST api
```

### Submission decision detail

```mermaid
flowchart TD
  START[submitForm] --> MARK[Mark all touched + validate]
  MARK -->|invalid| SCROLL[Scroll to first invalid control]
  MARK -->|valid| TYPE{userType}
  TYPE -->|ANONYMOUS| COOKIE[Get/set anonymous-user-id cookie]
  TYPE -->|Email| EMAIL[userId = userEmail]
  COOKIE --> BUILD[Build UserResponseInfo]
  EMAIL --> BUILD
  BUILD --> POST[POST /api/v1/user-response]
  POST -->|ok| NAV["navigate /success"]
  POST -->|fail| ALERT[alert error]

  classDef user fill:#f3e8ff,stroke:#7c3aed
  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef api fill:#fef3c7,stroke:#d97706
  class START,MARK,SCROLL,TYPE,COOKIE,EMAIL,BUILD,NAV,ALERT ang
  class POST api
```

### Payload shape (`UserResponseInfo`)

```text
{
  surveyId: string,          // from loaded survey
  userId: string,            // cookie id OR email
  demographics: QuestionInfo[],
  userAnswers: QuestionInfo[]
}
```

---

## 6. Survey response viewing workflow

```mermaid
flowchart TD
  subgraph User["User actions"]
    U1[Open Results from nav or home CTA]
    U2[Change break-down dimension]
    U3[Optionally open /summary manually]
  end

  subgraph Angular["Angular"]
    RC[ResultComponent /result]
    CHART[Chart.js bar charts<br/>q5 salaries, q6 law & order]
    DEMO[Hardcoded q5Data / q6Data]
    SM[SummaryComponent /summary<br/>static % text]
  end

  subgraph Missing["Not wired"]
    API["Live aggregates API"]
  end

  U1 --> RC --> DEMO --> CHART
  U2 --> RC
  U3 --> SM
  RC -.->|commented intent| API

  classDef user fill:#f3e8ff,stroke:#7c3aed
  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef part fill:#f3f4f6,stroke:#6b7280,stroke-dasharray: 5 5
  class U1,U2,U3 user
  class RC,CHART,DEMO,SM ang
  class API,Missing part
```

**Implemented viewing:** demo charts on `/result`, static copy on `/summary`.  
**Not implemented:** browsing individual response records or live aggregates.

---

## 7. Data visualization workflow

```mermaid
flowchart TB
  subgraph LivePath["Partial: live analytics path (orphaned)"]
    SS[SurveyService]
    AN["GET localhost:8000/api/v1/survey-analyzer/analyze"]
    AV[AnalysisViewerComponent]
    TAB[Crosstab HTML tables]
  end

  subgraph DemoPath["Implemented UI: demo charts"]
    RC[ResultComponent]
    SEL[mat-select dimension:<br/>voting | age | district]
    CJ[Chart.js canvas]
  end

  SS --> AN --> AV --> TAB
  RC --> SEL --> CJ

  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef api fill:#fef3c7,stroke:#d97706
  classDef part fill:#f3f4f6,stroke:#6b7280,stroke-dasharray: 5 5
  class RC,SEL,CJ ang
  class AN api
  class SS,AV,TAB,LivePath part
```

```mermaid
sequenceDiagram
  participant User
  participant Result as ResultComponent
  participant Chart as Chart.js

  User->>Result: Open /result
  Result->>Chart: register + renderSalaries/renderLawOrder
  Chart-->>User: Bar charts (demo %)
  User->>Result: Change dimension mat-select
  Result->>Chart: destroy + rebuild chart for dim
  Chart-->>User: Updated demo bars
```

---

## 8. Complete navigation flow between Angular pages

```mermaid
flowchart LR
  subgraph Shell["AppComponent shell"]
    HDR[Header: Home | Surveys | Results | Sign In/Out]
    OUT[router-outlet]
  end

  subgraph Routes["app-routing.module.ts"]
    R0["'' → redirect /home"]
    R1["/home"]
    R2["/surveys"]
    R3["/success"]
    R4["/result"]
    R5["/summary"]
  end

  HDR --> R1
  HDR --> R2
  HDR --> R4
  R0 --> R1
  R1 -->|CTA Surveys| R2
  R1 -->|CTA Results| R4
  R2 -->|submit OK| R3
  R3 -->|Back to home| R1
  R5 -.->|no nav link| R5

  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef part fill:#f3f4f6,stroke:#6b7280,stroke-dasharray: 5 5
  class HDR,OUT,R0,R1,R2,R3,R4 ang
  class R5 part
```

### Route ↔ component map

| Path | Component class | Selector |
|------|-----------------|----------|
| `/home` | `HomeComponent` | `app-home` |
| `/surveys` | `SurveyFormComponent` | `app-survey-form` |
| `/success` | `SuccessComponent` | `app-success` |
| `/result` | `ResultComponent` | `app-result` |
| `/summary` | `SummaryComponent` | `app-summary` |
| *(none)* | `AnalysisViewerComponent` | `app-analysis-viewer` |

---

## 9. System context (components ↔ APIs ↔ external)

```mermaid
flowchart TB
  subgraph Browser["Browser — Angular SPA"]
    AC[AppComponent + AuthService]
    HOME[HomeComponent]
    SURVEY[SurveyFormComponent + FormDataService + CookieService]
    RESULT[ResultComponent + Chart.js]
    SUMMARY[SummaryComponent]
    ORPHAN[AnalysisViewerComponent + SurveyService]
  end

  subgraph Cognito["External — AWS Cognito"]
    HU[Hosted UI login/logout]
    TOK[/oauth2/token]
  end

  subgraph SurveyAPI["Backend — public-lens-service :8080"]
    SAPI["/api/v1/survey/{id}"]
    RAPI["/api/v1/user-response"]
  end

  subgraph AnalyticsAPI["Backend — analytics :8000"]
    AAPI["/api/v1/survey-analyzer/analyze"]
  end

  AC <--> HU
  AC --> TOK
  SURVEY --> SAPI
  SURVEY --> RAPI
  ORPHAN -.-> AAPI
  HOME --- SURVEY
  SURVEY --- RESULT
  RESULT --- SUMMARY

  classDef ang fill:#ccfbf1,stroke:#0f766e
  classDef ext fill:#dbeafe,stroke:#2563eb
  classDef api fill:#fef3c7,stroke:#d97706
  classDef part fill:#f3f4f6,stroke:#6b7280,stroke-dasharray: 5 5
  class AC,HOME,SURVEY,RESULT,SUMMARY ang
  class HU,TOK,Cognito ext
  class SAPI,RAPI,AAPI,SurveyAPI,AnalyticsAPI api
  class ORPHAN part
```

---

## Diagram usage tips

- Prefer viewing this file in a Mermaid preview for stakeholders.
- Dashed / grey nodes mean **partial or unfinished** behaviour — do not treat them as shipped product features.
- For sequence vs flowchart: use sequence diagrams when explaining auth or HTTP timing; use flowcharts for page navigation.
