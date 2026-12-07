
from pathlib import Path
import csv


DATA_DIR = Path("data/raw")


def check_file(file_path):
    """Check whether a dataset file exists and is non-empty."""

    if not file_path.exists():
        return "Missing"

    if file_path.stat().st_size == 0:
        return "Empty"

    return "Available"


def validate_sample(sample_id, group):
    """Validate files belonging to one sample group."""

    prefix = f"{sample_id}_{group}"

    required_files = [
        DATA_DIR / f"{prefix}.hdr",
        DATA_DIR / f"{prefix}.hyspex",
        DATA_DIR / f"{prefix}_leaf1.csv",
        DATA_DIR / f"{prefix}_leaf2.csv",
        DATA_DIR / f"{prefix}_leaf3.csv"
    ]

    print(f"\nChecking dataset: {prefix}")
    print("-" * 40)

    all_available = True

    for file_path in required_files:
        status = check_file(file_path)

        print(f"{file_path.name}: {status}")

        if status != "Available":
            all_available = False

    return all_available


def inspect_csv(csv_path):
    """Inspect the structure of a leaf annotation CSV."""

    if not csv_path.exists():
        print("CSV file not found:", csv_path.name)
        return

    try:
        with csv_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.reader(file)
            rows = list(reader)

        print("\nCSV Inspection:", csv_path.name)

        if rows:
            print("Column headings:", rows[0])
            print("Number of data rows:", max(0, len(rows) - 1))
        else:
            print("CSV file is empty.")

    except (OSError, csv.Error) as error:
        print("CSV inspection error:", error)


def main():
    print("=" * 45)
    print(" TERRASPECTRA DATASET VALIDATION")
    print("=" * 45)

    samples = ["01", "02", "03"]
    groups = ["D", "G"]

    valid_count = 0
    total_count = 0

    for sample in samples:
        for group in groups:
            total_count += 1

            if validate_sample(sample, group):
                valid_count += 1

    print("\n========== FINAL REPORT ==========")
    print("Complete groups:", valid_count)
    print("Total groups checked:", total_count)
    print("Incomplete groups:", total_count - valid_count)

    inspect_csv(DATA_DIR / "01_D_leaf1.csv")


if __name__ == "__main__":
    main()
