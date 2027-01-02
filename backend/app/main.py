"""FastAPI application entrypoint, router registration, middleware, and health checks."""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth import router as auth_router
from app.api.v1.customers import credit_history_router, customers_router
from app.api.v1.fraud import fraud_alerts_router, investigations_router
from app.api.v1.loans import (
    applications_router,
    approvals_router,
    products_router,
    repayments_router,
)
from app.api.v1.portfolio_reports import (
    dashboard_router,
    portfolio_router,
    reports_router,
)
from app.api.v1.risk_ml import (
    credit_risk_router,
    default_prediction_router,
    ml_models_router,
)
from app.api.v1.system import audit_router, notifications_router, settings_router
from app.api.v1.users_rbac import (
    branches_router,
    permissions_router,
    roles_router,
    users_router,
)
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.middleware.security_middleware import (
    CorrelationIdMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)


def create_application() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    configure_logging()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Production-oriented Banking & Credit Risk Analytics Platform with RBAC, "
            "loan lifecycle workflows, credit risk scoring, ML default prediction, "
            "fraud pattern monitoring, and financial reporting."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, enabled=settings.APP_ENV != "test")
    app.add_middleware(CorrelationIdMiddleware)

    register_exception_handlers(app)

    api_v1 = APIRouter(prefix=settings.API_V1_PREFIX)
    api_v1.include_router(auth_router)
    api_v1.include_router(users_router)
    api_v1.include_router(roles_router)
    api_v1.include_router(permissions_router)
    api_v1.include_router(branches_router)
    api_v1.include_router(customers_router)
    api_v1.include_router(credit_history_router)
    api_v1.include_router(products_router)
    api_v1.include_router(applications_router)
    api_v1.include_router(approvals_router)
    api_v1.include_router(repayments_router)
    api_v1.include_router(credit_risk_router)
    api_v1.include_router(default_prediction_router)
    api_v1.include_router(ml_models_router)
    api_v1.include_router(fraud_alerts_router)
    api_v1.include_router(investigations_router)
    api_v1.include_router(dashboard_router)
    api_v1.include_router(portfolio_router)
    api_v1.include_router(reports_router)
    api_v1.include_router(audit_router)
    api_v1.include_router(notifications_router)
    api_v1.include_router(settings_router)

    app.include_router(api_v1)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    return app


app = create_application()
# PR 007: Establish backend modular application architecture
