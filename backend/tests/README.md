# Student Navigator Test Suite

These tests cover the navigation service, graph/routing algorithm and FastAPI endpoints.

## Database isolation

The API tests override `get_db` with an in-memory SQLite database. They do not connect to configured MySQL or MongoDB. Keep this dependency override in place.

## Install and run

From the repository root:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m pip install httpx
python -m pytest tests -v
```

Run layers separately:

```powershell
python -m pytest tests/test_navigation_algorithm.py -v
python -m pytest tests/test_navigation_service.py -v
python -m pytest tests/test_navigation_api.py -v
```

Optional coverage:

```powershell
python -m pip install pytest-cov
python -m pytest tests --cov=app.services.navigation --cov=app.routers.navigation --cov-report=term-missing
```

## Coverage

- Algorithm: graph adjacency, edge directionality, invalid edge references, turn angles, turn direction, route choice, multiple entrances, disconnected routes and instructions.
- Service: active destinations, entrance mapping, route response structure, invalid/inactive/unmapped locations and unreachable destinations.
- API: authenticated/unauthenticated access, request validation, response structure and HTTP error handling.

## Notes

1. Tests use a deterministic synthetic graph. They do not prove that all production-campus edges follow actual walkways.
2. Follow automated tests with manual route checks against representative real campus destinations.
3. Distances are map units / approximate pixel weights, not metres or walking time.
4. The current API allows STUDENT, STAFF and ADMIN on both navigation endpoints. API tests exercise STUDENT access and unauthenticated rejection.
