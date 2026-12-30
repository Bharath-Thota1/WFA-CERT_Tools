import pandas as pd
import json
import argparse
import sys


# Columns to export
COLUMNS = [
    "TC Number",
    "Result",
    "Executed By",
    "Build ID"
]


def excel_to_json(excel_file, sheet_name, output_file):
    try:
        # Read selected sheet
        df = pd.read_excel(
            excel_file,
            sheet_name=sheet_name,
            engine="openpyxl"
        )

        # Verify requested columns exist
        missing_columns = [
            column for column in COLUMNS
            if column not in df.columns
        ]

        if missing_columns:
            print(
                f"Error: Columns not found: "
                f"{', '.join(missing_columns)}"
            )
            sys.exit(1)

        # Keep only required columns
        df = df[COLUMNS]

        # Convert blank cells / NaN to None -> JSON null
        df = df.astype(object).where(pd.notnull(df), None)

        # Convert Excel rows to JSON objects
        records = df.to_dict(orient="records")

        # Write JSON output
        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(
                records,
                file,
                indent=4,
                ensure_ascii=False,
                default=str
            )

        print("Conversion successful")
        print(f"Input Excel : {excel_file}")
        print(f"Sheet       : {sheet_name}")
        print(f"Columns     : {', '.join(COLUMNS)}")
        print(f"Rows        : {len(records)}")
        print(f"Output JSON : {output_file}")

    except FileNotFoundError:
        print(f"Error: Excel file not found: {excel_file}")
        sys.exit(1)

    except ValueError as error:
        print(f"Error reading Excel sheet: {error}")
        sys.exit(1)

    except Exception as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Convert selected columns from an Excel "
            "worksheet to JSON"
        )
    )

    parser.add_argument(
        "excel_file",
        help="Path to the input Excel file"
    )

    parser.add_argument(
        "sheet_name",
        help="Name of the Excel worksheet"
    )

    parser.add_argument(
        "output_file",
        help="Path/name of the output JSON file"
    )

    args = parser.parse_args()

    excel_to_json(
        args.excel_file,
        args.sheet_name,
        args.output_file
    )

#import pandas as pd
#import json
#
#EXCEL_FILE = "Bharath_Experiment.xlsx"
#SHEET_NAME = "Data"
#OUTPUT_FILE = "Data.json"
#
## Only these columns will be exported
#COLUMNS = [
#    "TC Number",
#    "Result",
#    "Executed By",
#    "Build ID"
#]
#
#df = pd.read_excel(
#    EXCEL_FILE,
#    sheet_name=SHEET_NAME,
#    engine="openpyxl"
#)
#
## Validate requested columns
#missing_columns = [col for col in COLUMNS if col not in df.columns]
#
#if missing_columns:
#    raise ValueError(
#        f"Columns not found in Excel: {missing_columns}"
#    )
#
## Select only required columns
#df = df[COLUMNS]
#
## Excel blanks -> JSON null
#df = df.astype(object).where(pd.notnull(df), None)
#
## Convert to JSON records
#records = df.to_dict(orient="records")
#
#with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
#    json.dump(
#        records,
#        f,
#        indent=4,
#        ensure_ascii=False,
#        default=str
#    )
#
#print(f"Converted sheet: {SHEET_NAME}")
#print(f"Columns: {', '.join(COLUMNS)}")
#print(f"Rows: {len(records)}")
#print(f"Output: {OUTPUT_FILE}")
#
#