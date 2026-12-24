"""Liveness and dependency readiness routes."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, Response, status

from careerlens.adapters.inbound.api.schemas.health import (
    ErrorEnvelope,
    HealthLiveResponse,
    ReadinessResponse,
)
from careerlens.application.use_cases.check_readiness import CheckReadiness

router = APIRouter(tags=["health"])


def get_readiness_use_case(request: Request) -> CheckReadiness:
    return cast(CheckReadiness, request.app.state.check_readiness)


@router.get(
    "/health/live",
    response_model=HealthLiveResponse,
    responses={404: {"model": ErrorEnvelope}, 500: {"model": ErrorEnvelope}},
)
async def live(request: Request) -> HealthLiveResponse:
    return HealthLiveResponse(status="alive", request_id=request.state.request_id)


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    responses={
        404: {"model": ErrorEnvelope},
        500: {"model": ErrorEnvelope},
        503: {"model": ReadinessResponse},
    },
)
async def ready(
    response: Response,
    request: Request,
    use_case: Annotated[CheckReadiness, Depends(get_readiness_use_case)],
) -> ReadinessResponse:
    result = await use_case.execute()
    if not result.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if result.ready else "not_ready",
        checks=result.checks,
        request_id=request.state.request_id,
    )
