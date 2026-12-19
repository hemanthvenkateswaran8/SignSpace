"""Health and model status endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request

from ...schemas.common import HealthResponse, ModelsResponse, ServiceState

router = APIRouter(tags=["system"])


def _services(request: Request):
    return request.app.state.services


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    services = _services(request)
    processor_available, _ = services.processor.availability()
    states = {
        "database": ServiceState.AVAILABLE if services.database_ready else ServiceState.UNAVAILABLE,
        "camera_processing": (
            ServiceState.AVAILABLE if processor_available else ServiceState.UNAVAILABLE
        ),
        "asl_model": next(
            (
                descriptor.status
                for descriptor in services.models.recognizer_descriptors
                if descriptor.language == "ASL"
            ),
            ServiceState.UNAVAILABLE,
        ),
        "isl_model": next(
            (
                descriptor.status
                for descriptor in services.models.recognizer_descriptors
                if descriptor.language == "ISL"
            ),
            ServiceState.UNAVAILABLE,
        ),
        "language_identifier": services.models.language_descriptor.status,
        "translator": services.models.translator_descriptor.status,
    }
    return HealthResponse(
        status="ok" if all(state == ServiceState.AVAILABLE for state in states.values()) else "degraded",
        version=services.settings.version,
        timestamp=datetime.now(timezone.utc),
        services=states,
    )


@router.get("/models", response_model=ModelsResponse)
def models(request: Request) -> ModelsResponse:
    services = _services(request)
    return ModelsResponse(
        language_identification=services.models.language_descriptor,
        recognizers=services.models.recognizer_descriptors,
        translator=services.models.translator_descriptor,
    )
