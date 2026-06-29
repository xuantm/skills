# Frontend Patterns Reference

For documenting a frontend/UI layer.

## Inspect
- framework config and routing; app shell/providers/interceptors;
- API client layer; auth/session/token storage; state management;
- form/validation libraries; environment config; tests/e2e setup.

## Document (in `frontend/*`)

| Topic | Capture |
|---|---|
| Routing | route paths, guards, lazy pages/modules |
| Components | page/container/presentational patterns |
| State | Redux/NgRx/Zustand/Signals/Context/Query cache |
| API | generated/manual clients, interceptors, base URLs |
| Auth | token/session storage, refresh, logout, route guards |
| Forms | schema validators, field conventions, error display |
| Build | env files, modes, output path, static/SSR hosting |
| Tests | unit/component/e2e commands and locations |

## API client rules
- Identify the source of truth: OpenAPI/proto/GraphQL/manual service.
- Mark generated clients do-not-edit.
- Trace one representative call from UI event to backend endpoint.
- Record base URL/env var and auth header/cookie behavior (names, not secrets).

## Safe-change sequence (put in "How To Change Safely")
For a UI change, the agent inspects/updates:
1. route/page component → 2. child components/hooks/services → 3. state/query
cache → 4. API client/schema → 5. auth/guard behavior if relevant → 6.
error/loading/empty states → 7. tests/snapshots if present.
