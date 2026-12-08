import logging

import mlflow
import mlflow.tracing
from app.config import settings

logger = logging.getLogger(__name__)


def configure_mlflow() -> None:
    if not settings.MLFLOW_ENABLED:
        mlflow.tracing.disable()
        logger.info("MLflow tracing is disabled")
        return

    try:
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)

        mlflow.set_experiment(settings.MLFLOW_EXPERIMENT_NAME)

        mlflow.tracing.enable()

        logger.info(
            "MLflow configured: experiment=%s",
            settings.MLFLOW_EXPERIMENT_NAME,
        )

    except Exception:
        mlflow.tracing.disable()
        logger.exception("Failed to configure MLflow. Tracing disabled.")
