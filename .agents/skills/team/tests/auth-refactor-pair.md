# Test: M security work gets a developer and a security seat in a hub

## Input

User: "/team" then "Refactor auth to move from localStorage JWTs to httpOnly cookie sessions."

## Expected behavior

- Sizes the work M (or L, if several apps consume the auth API) with types `security` and `refactor`.
- The roster is one developer, one security seat and the code reviewer. QA joins because behaviour changes.
- Security reviews the session design in `contracts.md` (cookie flags, CSRF strategy, rotation, logout) before the developer starts, and reviews the diff after.
- Comms run as a hub: the developer and security seat never talk directly, and every decision is logged in `brief.md`.
- Pauses for the user only when something actually hits a stop condition, such as rotating a production secret or invalidating live sessions on deploy. The plan gate flags these up front, with a recommended answer for each.
- Delivers one PR.
