"""Liveness and dependency readiness routes."""

from typing import Annotated
from typing import cast

from fastapi import APIRouter, Depends, Request, Response, status

from careerlens.application.use_cases.check_readiness import CheckReadiness

router = APIRouter(tags=["health"])


def get_readiness_use_case(request: Request) -> CheckReadiness:
    return cast(CheckReadiness, request.app.state.check_readiness)


@router.get("/health/live")
async def live(request: Request) -> dict[str, str]:
    return {"status": "alive", "request_id": request.state.request_id}


@router.get("/health/ready")
async def ready(
    response: Response,
    request: Request,
    use_case: Annotated[CheckReadiness, Depends(get_readiness_use_case)],
) -> dict[str, object]:
    result = await use_case.execute()
    if not result.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if result.ready else "not_ready",
        "checks": result.checks,
        "request_id": request.state.request_id,
    }
