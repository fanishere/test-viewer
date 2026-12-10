# DESIGN.md — test-viewer
---

## 1. System shape

**Three services: Next.js browser app, FastAPI API, Postgres.**

*Why:* The API needs of this app are small. FastAPI has low boilerplate and can be stood up quickly. React on Next.js is the obvious framework choice here, but I opt out of the BFF server and server components to keep this app simple.

Postgres is the default db if a new db is needed. Any other DB choices should be rationalized as why they would be a better fit. Uploaded files are parsed and not stored. FastAPI makes a db connection singleton on startup, crashes outright if it can't connect.

FastAPI and Postgres are dockerized for local dev ease and conformity.

## 2. Configuration & secrets (config.py, .env, compose)

.env file is shared by FastAPI and Postgres as one place to declare secrets and environment variables so they can be used but not hard-coded all over the place. Contains Postgres info, and CORS_ORIGINS. FastAPI loads the config in on startup into a Pydantic object.

## 2. Data model (schema.sql)

Grounded in the **Jenkins JUnit XSD**. I had to interview claude a bit on what test reporters generate and stumbled on that spec. 
Landed on these three tables: `test_run` → `test_suite_run` → `test_case_run`. In addition to matching the domain, they are extensible for future development if we wanted to keep track of something like, flakey tests.

**`BIGINT GENERATED ALWAYS AS IDENTITY` keys everywhere.**
*Why:* JUnit XML has no stable/reliable identifiers — I can't rely on anything in the xml to be unique. I need auto-incrementing primary key. No UUID column needed as we don't have plans for a distributed database.

**`received_at TIMESTAMPTZ NOT NULL DEFAULT now()` — Test XML timestamps aren't reliably there,
and we need a usable column to sort entries by. This naturally makes sense to be able to show most recent tests first. Any test runner that integrates with this would do it as part of the CI, so received_at should correspond to run time somewhat.

The remainder of the model fields, I relied on AI interpretation of the spec to determine what fields to add and whether they were nullable or not. One of the parts that scope is cut is, test suites can be nested. In this app, nested test suites will be flattened with `parent :: child` names.

Schema is stored in `schema.sql`, and set at postgres image time. Raw SQL is a security incident waiting to happen, so the FASTAPI app uses SQLModel as the ORM. The db needs of this app are pretty simple so any ORM would work here, if I prioritized the future, I would've chosen SQLAlchemy in order to avoid future constraints for writing complex queries. There is no method of running migrations, I did not think it was important to add for this small app.

## 4. JUnit parsing contract (api/app/junit.py)

I recognized the complexity with the XML parsing, as test runners can vary on output, and relied on AI to help me finalize the validation and parsing procedures needed.

I set an upload limit of 30MB just to set a reasonable constraint for this app. Realistically, test outputs can get much larger (for enterprise code bases). At higher file sizes, we would have to stream the file upload to cloud storage and move the file parsing to an asynchronous process outside of the web request<->response loop. The UI would show "processing" in the few seconds to few minutes that it would take to parse larger files asynchronously.

I also chose to not store the uploaded files. For standard reporting structures, it's recommended to keep the raw data in the event of the need to reprocess them. In the case of test reports, they naturally age out into irrelevance, and our parsing is a one-step process.

## 5. Upload endpoint — `POST /api/testruns/`

**Multipart: one or more `.xml` parts, or exactly one `.zip` part — never a
mix.** File kind is decided by filename extension, case-insensitive.

**Size caps: 30 MB total upload, 100 MB uncompressed for zips.**
I explained the 30MB validation limit above, the uncompressed limit is to set a limit on uploads that explode in size after decompression.

**Same validation failure returns the same 400 body**
`{"status": 400, "errors": [{"message": ...}]}` — no 413, no 422.
Client consistently gets an error message in the same format to bubble up to user.

**Zip hygiene:**
non-XML files are skipped because there's no work and it's safer security-wise to skip them.

Parsing is done as a separate to create the in-memory objects, as a unit-testable function. TestRun data is persisted in a single transaction to prevent incomplete uploads and small performance gains from batching it as a single write.

## 6. Read Endpoints — `GET /api/testruns` and `GET /api/testruns/[id]`

I relied on the design to inform the api response body of these two endpoints, and AI helped me with data serialization. Instead of relying on the XML for reported aggregates for suites, aggregates are computed from the raw test case data to ensure numbers line up. This includes counts for passed, failed, errored, skipped, as well as total suite run duration.

**404 on a missing run:** `{"detail": "test run not found"}`.

## 7. Frontend architecture (frontend/)

The base is the standard create-react-app setup, that creates a Next.js framework app containing React. All components are client components that just fetch from the API directly. If we needed a faster load of the content, both pages are good candidates for being made into server components, as all data needed in order to load the page is available in the url.

I picked MUI for the base component library, and the css-modules strategy for custom styling. A top level theme set in AppProviders helps keep styling consistent between these 2 pages without repeating code.
