
from datetime import datetime

from sqlalchemy import text

from src.db_connection import engine


# ============================================================
# 1. START PIPELINE LOG
# ============================================================

def start_pipeline_run(
    pipeline_name="Bundesliga Match Intelligence",
    run_type="FULL"
):
    query = text("""
        INSERT INTO etl_run_log (
            pipeline_name,
            run_type,
            started_at,
            status,
            records_extracted,
            records_transformed,
            records_loaded
        )
        VALUES (
            :pipeline_name,
            :run_type,
            :started_at,
            'RUNNING',
            0,
            0,
            0
        )
    """)

    with engine.begin() as connection:

        result = connection.execute(
            query,
            {
                "pipeline_name": pipeline_name,
                "run_type": run_type,
                "started_at": datetime.now()
            }
        )

        run_id = result.lastrowid

    print(f"ETL run started. Run ID: {run_id}")

    return run_id


# ============================================================
# 2. COMPLETE PIPELINE LOG
# ============================================================

def complete_pipeline_run(
    run_id,
    records_extracted=0,
    records_transformed=0,
    records_loaded=0
):

    query = text("""
        UPDATE etl_run_log
        SET
            completed_at = :completed_at,
            status = 'SUCCESS',
            records_extracted = :records_extracted,
            records_transformed = :records_transformed,
            records_loaded = :records_loaded,
            error_message = NULL
        WHERE run_id = :run_id
    """)

    with engine.begin() as connection:

        connection.execute(
            query,
            {
                "run_id": run_id,
                "completed_at": datetime.now(),
                "records_extracted": records_extracted,
                "records_transformed": records_transformed,
                "records_loaded": records_loaded
            }
        )

    print(f"ETL run {run_id} completed successfully.")


# ============================================================
# 3. RECORD PIPELINE FAILURE
# ============================================================

def fail_pipeline_run(run_id, error_message):

    query = text("""
        UPDATE etl_run_log
        SET
            completed_at = :completed_at,
            status = 'FAILED',
            error_message = :error_message
        WHERE run_id = :run_id
    """)

    with engine.begin() as connection:

        connection.execute(
            query,
            {
                "run_id": run_id,
                "completed_at": datetime.now(),
                "error_message": str(error_message)[:60000]
            }
        )

    print(f"ETL run {run_id} failed.")
    print(f"Error: {error_message}")
