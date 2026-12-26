
from src.etl_logger import (
    start_pipeline_run,
    complete_pipeline_run
)

# Start a test run
run_id = start_pipeline_run(
    pipeline_name="ETL Logger Test",
    run_type="TEST"
)

# Mark the test run as successful
complete_pipeline_run(
    run_id=run_id,
    records_extracted=100,
    records_transformed=95,
    records_loaded=95
)

print("ETL logger test completed.")
