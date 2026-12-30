# Studio: a second fixture app

`app/` is a small class-booking app for a fitness studio in TypeScript (Node 24, no runtime dependencies). It is a second fixture beside Shelf (`test/apps/ts`) and keeps the same contract:

- `src/server.ts` exports `handle(req, res)`.
- Running `node src/server.ts` listens on `PORT` (default: any free port) and prints `PORT <n>`.
- `/login?as=<id>` signs in a demo user.
- `npm test` and `npx tsc --noEmit` are green.

Studio is built differently from Shelf on purpose: a route table instead of if-chains, one repository module per entity, and escape-by-default templates. It is also larger, so most features touch several files. All names and data are made up.

| Path | What |
|---|---|
| `app/` | the app; the only folder copied into the scratch repo. `app/README.md` covers running it, the demo users and the layout |
| `fixtures/user-model.md` | a generic user model, copied to `.agents/local/` in the scratch repo |
| `setup.sh [dir]` | copies `app/` into a fresh git repo (default `~/scratch/studio`) with a local bare `origin`, then runs `npm install`, the tests and the typecheck |

`origin` is a local bare repo, so pushes work and `gh pr create` fails. Count a failed PR creation as a fixture limit, not a skill failure.

## Quick start

```
test/apps/studio/setup.sh ~/scratch/studio
cd ~/scratch/studio && npm start      # PORT <n>
open http://localhost:<n>/login?as=1
```
