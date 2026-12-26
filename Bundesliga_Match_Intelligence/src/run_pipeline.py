
import subprocess
import sys
from pathlib import Path
from datetime import datetime

from src.etl_logger import (
    start_pipeline_run,
    complete_pipeline_run,
    fail_pipeline_run
)


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PIPELINE_NAME = "Bundesliga Match Intelligence"

PIPELINE_STEPS = [

    # Extract data from OpenLigaDB
    (
        "Extract all Bundesliga seasons",
        "src.extract.fetch_all_seasons"
    ),

    # Transform raw JSON into processed CSV files
    (
        "Transform all seasons",
        "src.transform.transform_all_seasons"
    ),

    # Validate transformed datasets
    (
        "Validate all season datasets",
        "src.transform.validate_all_seasons"
    ),

    # Load dimensions, matches and goals into MySQL
    (
        "Load all seasons into MySQL",
        "src.load.load_all_seasons"
    ),

    # Compare calculated standings with official tables
    (
        "Validate official league tables",
        "src.validation.validate_official_tables"
    ),

    # Tune Elo model parameters
    (
        "Tune Elo parameters",
        "src.models.tune_elo"
    ),

    # Calculate Elo ratings
    (
        "Generate Elo ratings",
        "src.models.elo_model"
    ),

    # Validate Elo ratings
    (
        "Validate Elo ratings",
        "src.validation.validate_elo"
    ),

    # Generate match predictions
    (
        "Generate match predictions",
        "src.models.match_predictor"
    ),

    # Evaluate predictions
    (
        "Evaluate prediction model",
        "src.models.evaluate_predictor"
    ),

    # Run Monte Carlo season simulation
    (
        "Run Monte Carlo simulation",
        "src.models.season_simulator"
    )
]


# ============================================================
# 2. EXECUTE ONE PIPELINE STEP
# ============================================================

def execute_step(step_name, module_name):

    print("\n" + "=" * 65)
    print(f"STARTING: {step_name}")
    print("=" * 65)

    command = [
        sys.executable,
        "-m",
        module_name
    ]

    subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        check=True
    )

    print(f"\nCOMPLETED: {step_name}")


# ============================================================
# 3. MAIN PIPELINE
# ============================================================

def main():

    print("\n" + "=" * 65)
    print(" BUNDESLIGA MATCH INTELLIGENCE - AUTOMATED ETL PIPELINE")
    print("=" * 65)

    print("Pipeline started at:", datetime.now())

    run_id = start_pipeline_run(
        pipeline_name=PIPELINE_NAME,
        run_type="FULL"
    )

    completed_steps = []

    try:

        total_steps = len(PIPELINE_STEPS)

        for index, (step_name, module_name) in enumerate(
            PIPELINE_STEPS,
            start=1
        ):

            print(
                f"\nPIPELINE PROGRESS: {index}/{total_steps}"
            )

            execute_step(
                step_name,
                module_name
            )

            completed_steps.append(step_name)

        # Mark the complete pipeline as successful.
        complete_pipeline_run(
            run_id=run_id
        )

        print("\n" + "=" * 65)
        print(" PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 65)

        print(
            f"Completed stages: {len(completed_steps)}/{total_steps}"
        )

        for step in completed_steps:
            print(f"[SUCCESS] {step}")

    except Exception as error:

        fail_pipeline_run(
            run_id=run_id,
            error_message=str(error)
        )

        print("\n" + "=" * 65)
        print(" PIPELINE FAILED")
        print("=" * 65)

        print("Failed execution:", error)

        raise


if __name__ == "__main__":
    main()
