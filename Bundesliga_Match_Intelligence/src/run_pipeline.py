
import subprocess
import sys
from pathlib import Path

from src.etl_logger import (
    start_pipeline_run,
    complete_pipeline_run,
    fail_pipeline_run
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent


STAGES = [
    (
        "Fetch all seasons",
        "src.extract.fetch_all_seasons"
    ),
    (
        "Transform all seasons",
        "src.transform.transform_all_seasons"
    ),
    (
        "Validate all seasons",
        "src.transform.validate_all_seasons"
    ),
    (
        "Load all seasons into MySQL",
        "src.load.load_all_seasons"
    ),
    (
        "Data Quality Checks",
        "src.validation.data_quality_checks"
    ),
    (
        "Validate official league tables",
        "src.validation.validate_official_tables"
    ),
    (
        "Tune Elo parameters",
        "src.models.tune_elo"
    ),
    (
        "Calculate Elo ratings",
        "src.models.elo_model"
    ),
    (
        "Validate Elo ratings",
        "src.validation.validate_elo"
    ),
    (
        "Train match predictor",
        "src.models.match_predictor"
    ),
    (
        "Evaluate match predictor",
        "src.models.evaluate_predictor"
    ),
    (
        "Run season simulation",
        "src.models.season_simulator"
    )
]


def run_stage(stage_name, module_name):
    print("\n" + "=" * 65)
    print(f"STARTING: {stage_name}")
    print("=" * 65)

    subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=PROJECT_ROOT,
        check=True
    )

    print(f"\nCOMPLETED: {stage_name}")


def main():
    run_id = start_pipeline_run(
        pipeline_name="Bundesliga Intelligence Pipeline",
        run_type="FULL"
    )

    try:
        for index, (stage_name, module_name) in enumerate(STAGES, start=1):
            print(f"\nSTAGE {index}/{len(STAGES)}")

            run_stage(stage_name, module_name)

        complete_pipeline_run(
            run_id,
            records_extracted=0,
            records_transformed=0,
            records_loaded=0
        )

        print("\n" + "=" * 65)
        print("PIPELINE COMPLETED SUCCESSFULLY!")
        print("=" * 65)

    except subprocess.CalledProcessError as error:
        error_message = (
            f"Pipeline failed while executing a stage. "
            f"Exit code: {error.returncode}"
        )

        fail_pipeline_run(run_id, error_message)

        print("\n" + "=" * 65)
        print("PIPELINE FAILED!")
        print(error_message)
        print("=" * 65)

        sys.exit(1)

    except Exception as error:
        fail_pipeline_run(run_id, str(error))

        print("\nPIPELINE FAILED!")
        print(f"Error: {error}")

        sys.exit(1)


if __name__ == "__main__":
    main()
