# Warrant Tech Stack

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Rule for this document. No version number below has been checked. Every version reads VERIFY AT BUILD, meaning: install on day one, record the installed version, and write it here. Licences are my recollection and are UNVERIFIED. Read each licence file before the README states anything.

Implementation status: nothing is installed or built.

---

## 1. Stack

| Layer | Choice | Version | Why | Licence (UNVERIFIED) |
|---|---|---|---|---|
| Backend | Python with FastAPI | VERIFY AT BUILD | Fast to build, typed, async, native WebSocket support, and the builder can read it | Recollection: permissive. Check |
| Validation | pydantic | VERIFY AT BUILD | Validates planner JSON and the finding schema | Recollection: permissive. Check |
| HTTP client | httpx | VERIFY AT BUILD | Async calls to ZAP and LLM endpoints | Recollection: permissive. Check |
| State | SQLite | VERIFY AT BUILD | Single file, no server, enough for one analyst and the audit chain | Public domain per its own statement. Check |
| XML parsing | defusedxml | VERIFY AT BUILD | Safe parsing for every untrusted XML file. Used regardless of what ElementTree does by default | Check |
| CVSS | the cvss Python package | VERIFY AT BUILD | Deterministic scoring from a vector, so no model ever computes a score | Check |
| Report | Jinja2 templates rendered by WeasyPrint | VERIFY AT BUILD | HTML and CSS to PDF with no browser. Needs system libraries inside the image | Recollection: permissive. Check |
| Frontend | Next.js (App Router) with React and TypeScript | VERIFY AT BUILD | Builder's preferred stack, strong AI tool support, file based routing for the five screens. Used as a client side shell only. All logic stays in FastAPI | Recollection: permissive. Check |
| LLM access | One router module | n/a | Fallback lists, cache, budget, record and replay in one place | Own code |
| Gemini | Google Gemini SDK, free tier API key | VERIFY AT BUILD | Available key. One model family | Service terms, check |
| xAI and OpenRouter | OpenAI compatible endpoints through httpx or the OpenAI SDK | VERIFY AT BUILD | Second family for thesis versus antithesis. Endpoint compatibility is UNVERIFIED | Service terms, check |
| Network scanner | Nmap | VERIFY AT BUILD | Required tool. XML output is parseable | Nmap uses its own custom licence, not a standard open source one. Read it before shipping an image |
| Web scanner | OWASP ZAP daemon | VERIFY AT BUILD | Required tool. REST API. Alerts carry cweid, evidence, confidence | Recollection: Apache 2.0. Check |
| Web scanner | Nikto | VERIFY AT BUILD | Required tool. Output quality is uneven, so test it early | Recollection: GPL. Check |
| Practice targets | OWASP Juice Shop, DVWA | VERIFY AT BUILD | Standard lab apps with published vulnerability lists | Recollection: MIT and GPL. Check |
| Runtime | Docker and docker compose | VERIFY AT BUILD | Isolated lab, one command start | Check |

DECISION. Heterogeneous model families. Planned pairing is Gemini on one side and Grok or an OpenRouter model on the other. The Grok (xAI) versus Groq question is unresolved. Resolve it on day one by looking at which console the key came from.

## 1.1 Installed versions, recorded 2 Nov 2026 from the real installs

| Item | Version actually installed | Note |
|---|---|---|
| Python | 3.11.15 | System interpreter |
| FastAPI | 0.162.0 | In backend/.venv, pip 24.0 with the truststore feature because pip's own CA bundle fails on this network. VERIFIED by pip list |
| uvicorn | 0.54.0 | With standard extras. VERIFIED |
| pydantic | 2.14.2 | VERIFIED. Starlette 1.10.0 comes with it |
| Node | 22.18.0 | System interpreter. npm 11.5.2 |
| Next.js | 16.4.4 | create-next-app latest, App Router scaffold with TypeScript, src dir, ESLint 9, no Tailwind. VERIFIED from package.json |
| React | 19.3.0 | Installed with Next 16.4.4. VERIFIED |
| Next.js 16 warning | ACTIVE | The scaffold writes frontend/AGENTS.md warning that Next 16 differs from older training data. Before writing Phase 6 code, read the guides under frontend/node_modules/next/dist/docs. Page params behavior must be checked against these local docs. UNVERIFIED until done |
| npm audit | 16 moderate vulnerabilities reported by create-next-app | UNRESOLVED. Do not run audit fix --force blindly. Review the list during step 1.3 with the builder |
| Docker | NOT INSTALLED on this machine | Blocker for step 1.2 (lab compose). The builder must install Docker Desktop. The registry itself is reachable; npm installs worked |
| pytest | 9.2.0 | Test runner, added on the builder's agreement 2 Nov 2026 for test first development. Dev dependency only. VERIFIED |
| Jinja2 | 3.1.6 | Installed 3 Nov 2026 for HTML report templates. VERIFIED by import |
| WeasyPrint | 70.0 | Installed 4 Nov 2026 for PDF export. Native GTK libraries (libgobject) are missing on this Windows host, so PDF rendering fails here. Rendering inside the container is UNVERIFIED (docs/16 section 4 item 6) |
| defusedxml | 0.7.1 | Installed 3 Nov 2026 for Nmap XML parsing. pip install defusedxml. VERIFIED by pip list |
| httpx | 0.28.1 | Installed 3 Nov 2026 for ZAP REST API client. certifi 2026.10.23, httpcore 1.0.9. VERIFIED by pip list |
| cvss | not yet installed | Its version row stays VERIFY AT BUILD until the step that needs it |

## 1.2 Scanner and lab images, recorded 23 Dec 2026

Pinned by digest in lab/docker-compose.yml. VERIFIED by docker pull and a version command on the build laptop.

| Image | Version | Note |
|---|---|---|
| instrumentisto/nmap | Nmap 7.98 | Started per action, removed after |
| ghcr.io/sullo/nikto | Nikto 2.5.0 | Started per action, removed after |
| postgis/postgis:16-3.4 | Throwaway database for the CivicFix target, pinned by digest in targets/civicfix |
| ghcr.io/zaproxy/zaproxy | stable tag, see digest | Long running daemon |
| bkimminich/juice-shop | latest tag, see digest | Lab target on 127.0.0.1:3001 |
| projectdiscovery/nuclei | latest tag, see digest. Templates kept in a volume | Started per action, removed after |
| ghcr.io/testssl/testssl.sh | 3.3dev | Started per action, removed after |
| warrant-whatweb | WhatWeb 0.5.5, built from lab/whatweb on a pinned debian:stable-slim | Started per action, removed after |
| warrant-capture | tshark, Alpine package on a pinned alpine:3.24, built from lab/capture | Runs for the length of each plain HTTP scan step, then removed |
| caddy:alpine | latest tag, see digest | HTTPS copy of Juice Shop on 127.0.0.1:3443, self signed |

## 2. Deliberate omissions

1. No Postgres, Redis, Celery or message queue. One analyst, one process, SQLite.
2. No authentication layer. Local only.
3. No ORM beyond what is needed. Plain SQL keeps the audit chain easy to explain.
4. No browser automation. ZAP handles web crawling.
5. No hosted deployment. Scanners must reach the lab from the laptop.
6. No Next.js API routes, server actions or server side data fetching. Next.js is only the frontend shell. A second backend would duplicate logic and split the audit trail.
7. No UI kit or CSS framework. Plain CSS variables from docs/13-design.md. If you want shadcn components, add them here first and keep them inside the design tokens.
8. Next.js version warning. Earlier projects noted that newer Next.js versions make page params asynchronous, so generated code written for older versions can break. Record the installed version and check the docs for it. VERIFY AT BUILD.

## 3. Docker compose services

DECISION, draft.

| Service | Purpose | Notes |
|---|---|---|
| backend | FastAPI app, Nmap and Nikto installed in the image, WeasyPrint system libraries | Binds to localhost only |
| frontend | Next.js app, production build served locally, dev server while building | Binds to localhost only |
| zap | ZAP daemon with API key | Not exposed outside the compose network except localhost if needed |
| juiceshop | Practice target | Localhost only |
| dvwa | Practice target | DVWA normally needs a database container. VERIFY AT BUILD whether it needs a separate service |

Network. One isolated compose network. Published ports bound to 127.0.0.1. Scope for practice runs is the compose network range only. When the organizer lab is released, the registered scope switches to the lab ranges.

## 4. Process model

DECISION. The backend launches Nmap and Nikto as subprocesses with timeouts and talks to ZAP over HTTP with status polling. Run status goes to the UI over WebSocket. No parallel scans in P0. Agent concurrency causes bugs, so P0 runs one action at a time.

## 5. Day one verification list

1. Install and record versions of Python, Node, Next.js, Docker, Nmap, Nikto, ZAP and the image tags for Juice Shop and DVWA.
2. Confirm Nikto JSON output is valid on a real run.
3. Confirm ZAP API calls work with the API key and that status polling endpoints behave as expected.
4. Confirm WeasyPrint renders a PDF inside the backend container.
5. Read the actual free tier limits for Gemini, OpenRouter and xAI.
6. Read licence files for Nmap, ZAP, Nikto, DVWA, Juice Shop and the Python packages.
7. Record laptop OS and RAM and size the lab to fit.

## 6. Licensing assumptions for the README

UNVERIFIED. Warrant source is original code written during the event. Third party tools are installed in Docker images, not modified or redistributed by the repo. The README will list every third party tool, library and model with its licence once checked, and will disclose that the gateway design derives from an earlier personal project and was reimplemented during the event.

## 7. Skills, frontend tooling

| Name | Source | Licence | Install (builder runs) | Status |
|---|---|---|---|---|
| UI UX Pro Max | github.com/nextlevelbuilder/ui-ux-pro-max-skill | MIT, VERIFIED from the repo LICENSE file, Copyright 2024 Next Level Builder | npm install -g ui-ux-pro-max-cli, then uipro init --ai opencode (the README lists opencode and a universal target that writes to .agents/skills) | Not installed |
| Impeccable | github.com/pbakaus/impeccable | Apache 2.0, VERIFIED from the repo LICENSE file | npx impeccable install from the project root | Not installed |

Use restriction per session rules step 1.0. These skills are used for craft only, inside the tokens of docs/13-design.md: accessibility, contrast, spacing, keyboard use, focus handling, loading, empty and error states, and review of finished screens. UI UX Pro Max advertises design system generation and new palettes and styles. Do not let it generate, adopt or recommend a design system, palette, font set or visual style. The design authority is docs/13-design.md, docs/09-ui-spec.md and docs/14-frontend-guidelines.md. No library a skill recommends (shadcn, Tailwind, animation packages) is added unless this document records it first with the builder's agreement. Skill engine binaries download at install time, so the installed versions stay UNVERIFIED until the builder runs the installers, then record them above.

Filenames these tools may create (UNVERIFIED until install): PRODUCT.md and DESIGN.md from Impeccable. DESIGN.md must not drift from docs/13-design.md and should not be committed unless the builder decides otherwise.

## 8. Not implemented

Nothing in this document is installed or built yet. The skill entries above record what exists as a third party resource, not what is installed.
