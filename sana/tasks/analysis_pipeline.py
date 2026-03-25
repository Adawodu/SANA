"""Background task: compute indicators and generate signals after data ingestion."""

import logging

from sqlalchemy.exc import SQLAlchemyError

from sana.database import SessionLocal

logger = logging.getLogger(__name__)


def run_analysis_pipeline():
    """Compute all active indicators and generate signals."""
    from sana.core.indicator_engine import IndicatorEngine
    from sana.core.signal_generator import SignalGenerator

    db = SessionLocal()
    try:
        # Step 1: Compute indicators
        engine = IndicatorEngine(db)
        indicator_results = engine.compute_all()
        logger.info(f"Indicator computation: {indicator_results}")

        # Step 2: Generate signals
        generator = SignalGenerator(db)
        signals = generator.generate_all_signals()
        logger.info(f"Signal generation: {len(signals)} signals")
    except SQLAlchemyError:
        logger.exception("Analysis pipeline failed: database error")
        db.rollback()
    except (ValueError, KeyError):
        logger.exception("Analysis pipeline failed: data error")
    except Exception:
        logger.exception("Analysis pipeline failed: unexpected error")
    finally:
        db.close()
