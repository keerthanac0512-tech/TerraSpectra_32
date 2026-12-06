
from pathlib import Path
import re
import json


def read_hdr_file(hdr_path):
    """Read and validate an ENVI header file."""

    hdr_path = Path(hdr_path)

    if not hdr_path.exists():
        raise FileNotFoundError(
            f"Header file not found: {hdr_path}"
        )

    if hdr_path.suffix.lower() != ".hdr":
        raise ValueError("Please provide an ENVI .hdr file.")

    content = hdr_path.read_text(
        encoding="utf-8",
        errors="replace"
    )

    return content


def extract_field(content, field):
    """Extract a metadata field from the header."""

    pattern = rf"(?im)^\s*{re.escape(field)}\s*=\s*(.+)$"
    match = re.search(pattern, content)

    if match:
        return match.group(1).strip()

    return "Not available"


def extract_wavelengths(content):
    """Extract spectral wavelength information."""

    match = re.search(
        r"(?is)wavelength\s*=\s*\{(.*?)\}",
        content
    )

    if not match:
        return []

    values = match.group(1).split(",")

    return [
        value.strip()
        for value in values
        if value.strip()
    ]


def inspect_hyperspectral_image(hdr_path):
    """Inspect hyperspectral image metadata."""

    try:
        content = read_hdr_file(hdr_path)

        metadata_fields = [
            "description",
            "samples",
            "lines",
            "bands",
            "header offset",
            "file type",
            "data type",
            "interleave",
            "byte order"
        ]

        metadata = {}

        for field in metadata_fields:
            metadata[field] = extract_field(
                content, field
            )

        wavelengths = extract_wavelengths(content)

        print("\n================================")
        print(" TERRASPECTRA DATA INSPECTION")
        print("================================")

        for field, value in metadata.items():
            print(f"{field.title()}: {value}")

        print("\n--- Spectral Information ---")
        print("Number of wavelengths:", len(wavelengths))

        if wavelengths:
            print("First wavelength:", wavelengths[0])
            print("Last wavelength:", wavelengths[-1])

        print("\n--- Dataset Summary ---")

        if metadata["samples"] != "Not available":
            print("Image width:", metadata["samples"])

        if metadata["lines"] != "Not available":
            print("Image height:", metadata["lines"])

        if metadata["bands"] != "Not available":
            print("Spectral bands:", metadata["bands"])

        print("\nMetadata inspection completed!")

        return metadata

    except (FileNotFoundError, ValueError) as error:
        print("Error:", error)
        return None


if __name__ == "__main__":
    header_file = "data/raw/01_D.hdr"

    result = inspect_hyperspectral_image(header_file)

    if result:
        output_path = Path("data/processed/metadata.json")
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(result, file, indent=4)

        print("\nMetadata saved to:", output_path)
