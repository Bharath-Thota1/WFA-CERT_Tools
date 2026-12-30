import pandas as pd
from openpyxl import load_workbook
from tkinter import Tk
from tkinter.filedialog import askopenfilename


# ==========================================================
# FILE SELECTION
# ==========================================================

root = Tk()
root.withdraw()
root.attributes("-topmost", True)

print("Select Excel1 (Coverage Report)")

excel1 = askopenfilename(
    parent=root,
    title="Select Excel1 - Coverage Report",
    filetypes=[("Excel Files", "*.xlsx *.xlsm")]
)

if not excel1:
    root.destroy()
    raise Exception("Excel1 not selected")

print("Select Excel2 (Samsung Workbook)")

excel2 = askopenfilename(
    parent=root,
    title="Select Excel2 - Samsung Workbook",
    filetypes=[("Excel Files", "*.xlsx *.xlsm")]
)

root.destroy()

if not excel2:
    raise Exception("Excel2 not selected")

if excel1 == excel2:
    raise Exception("Excel1 and Excel2 must be different files")

print("\nSelected Files")
print("=" * 60)
print("Excel1 :", excel1)
print("Excel2 :", excel2)
print("=" * 60)


# ==========================================================
# NORMALIZE TEST CASE ID
# ==========================================================

def normalize_tc_id(value):

    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.endswith(".0"):
        value = value[:-2]

    return value


# ==========================================================
# NORMALIZE RESULT
# ==========================================================

def normalize_result(value):

    if pd.isna(value):
        return "NT"

    value = str(value).strip().upper()

    if value in ["PASS", "PASSED"]:
        return "PASS"

    if value in ["FAIL", "FAILED"]:
        return "FAIL"

    return "NT"


# ==========================================================
# NORMALIZE COLUMN HEADER
# ==========================================================

def normalize_header(value):

    if value is None:
        return ""

    return " ".join(str(value).strip().upper().split())


# ==========================================================
# READ EXCEL1
# ==========================================================

df = pd.read_excel(
    excel1,
    sheet_name="Test_Results",
    engine="openpyxl"
)

df.columns = df.columns.str.strip()

required_columns = [
    "SS TP Worksheet",
    "SS TP TC ID 4.3.1",
    "Result Cumulative",
    "Issues Cumulative"
]

for column in required_columns:

    if column not in df.columns:
        raise Exception(
            "Column '{}' not found in Excel1".format(column)
        )


# ==========================================================
# OPEN EXCEL2
# ==========================================================

wb = load_workbook(excel2)


# ==========================================================
# WORKSHEET MAPPING
# ==========================================================

worksheet_mapping = {

    "160MHz Bandwidth": "1.4 160MHz Bandwidth",
    "6GHz Band": "1.5 6GHz Band",
    "802.11kv": "12. 802.11kv",
    "802.11mc_11az": "16. 802.11mc_11az",
    "Co-ex": "1.1 Co-ex",
    "Co-ex (LE audio)": "1.1 Co-ex (LE audio)",
    "Coex with BLE": "1.2. Coex with BLE",
    "Concurrency": "6. Concurrency",
    "Local Packet Capture": "17. Local Packet Capture",
    "MCC": "4. MCC",
    "NAN": "3.1 NAN",
    "NAN STD+": "5. NAN STD+",
    "NCHO": "9.NCHO",
    "P2P": "3. P2P",
    "Roaming": "10.Roamming",
    "SoftAP": "2. SoftAP",
    "SoftAP(RSDB)": "2.1 SoftAP(RSDB)",
    "STA": "1. STA",
    "STA 11ax": "1.3 STA 11ax",
    "STA 11be": "1.6 STA 11be",
    "TDLS": "8. TDLS"
}


# ==========================================================
# RESULT COLUMN MAPPING
# ==========================================================

result_column_mapping = {

    "P2P": "PASS/FAIL",
    "NAN": "PASS/FAIL",

    "MCC": "Automatic Test Result",

    "NAN STD+": "Pass/Fail",
    "802.11kv": "Pass/Fail",

    "Concurrency": "PASS/FAIL/NA/NT",

    "TDLS": "Result",
    "NCHO": "Result",
    "Roaming": "Result"
}


# ==========================================================
# PROCESS EACH WORKSHEET
# ==========================================================

total_updated_rows = 0

for worksheet_name, target_sheet in worksheet_mapping.items():

    print("\n" + "=" * 80)
    print("PROCESSING :", worksheet_name)
    print("TARGET SHEET :", target_sheet)
    print("=" * 80)

    # ------------------------------------------------------
    # FILTER EXCEL1
    # ------------------------------------------------------

    filtered_df = df[
        df["SS TP Worksheet"]
        .astype(str)
        .str.strip()
        .eq(worksheet_name)
    ].copy()

    if filtered_df.empty:

        print("No data found for '{}'".format(worksheet_name))
        continue

    # ------------------------------------------------------
    # BUILD LOOKUP
    # ------------------------------------------------------

    lookup = {}

    for _, row in filtered_df.iterrows():

        tc_id = normalize_tc_id(
            row["SS TP TC ID 4.3.1"]
        )

        if not tc_id:
            continue

        result = normalize_result(
            row["Result Cumulative"]
        )

        issue = row.get("Issues Cumulative", "")

        if pd.isna(issue):
            issue = ""

        issue = str(issue).strip()

        lookup[tc_id] = {
            "result": result,
            "issue": issue
        }

    # ------------------------------------------------------
    # SUMMARY
    # ------------------------------------------------------

    total_cases = len(filtered_df)

    passed_cases = sum(
        1 for x in lookup.values()
        if x["result"] == "PASS"
    )

    failed_cases = sum(
        1 for x in lookup.values()
        if x["result"] == "FAIL"
    )

    nt_cases = sum(
        1 for x in lookup.values()
        if x["result"] == "NT"
    )

    print("Total Cases :", total_cases)
    print("PASS        :", passed_cases)
    print("FAIL        :", failed_cases)
    print("NT          :", nt_cases)

    print("\nFAILED CASES")
    print("-" * 80)

    failed_found = False

    for tc_id, data in lookup.items():

        if data["result"] == "FAIL":

            failed_found = True

            print(
                "TC ID={} | CR={}".format(
                    tc_id,
                    data["issue"]
                )
            )

    if not failed_found:
        print("No Failed Cases Found")

    # ------------------------------------------------------
    # CHECK TARGET SHEET
    # ------------------------------------------------------

    if target_sheet not in wb.sheetnames:

        print("Sheet not found :", target_sheet)
        continue

    ws = wb[target_sheet]

    # ------------------------------------------------------
    # DETERMINE EXPECTED RESULT COLUMN
    # ------------------------------------------------------

    expected_result_column = result_column_mapping.get(
        worksheet_name,
        "Test Result"
    )

    print("\nExpected Result Column :", expected_result_column)

    # ------------------------------------------------------
    # FIND HEADER ROW AND COLUMNS
    # ------------------------------------------------------

    header_row = None
    col_no = None
    col_result = None
    col_comment = None

    for row_num in range(1, min(ws.max_row, 50) + 1):

        row_headers = {}

        for col_num in range(1, ws.max_column + 1):

            value = ws.cell(
                row=row_num,
                column=col_num
            ).value

            header = normalize_header(value)

            if header:
                row_headers[header] = col_num

        if (
            "NO" in row_headers
            and normalize_header(expected_result_column) in row_headers
        ):

            header_row = row_num

            col_no = row_headers["NO"]

            col_result = row_headers[
                normalize_header(expected_result_column)
            ]

            col_comment = row_headers.get("COMMENT")

            if col_comment is None:
                col_comment = row_headers.get("COMMENTS")

            break

    if header_row is None:

        print(
            "Unable to find 'No' and '{}' headers in {}".format(
                expected_result_column,
                target_sheet
            )
        )

        continue

    print("Header Row        :", header_row)
    print("No Column         :", col_no)
    print("Result Column     :", col_result)
    print("Comment Column    :", col_comment)

    # ------------------------------------------------------
    # UPDATE EXCEL2
    # ------------------------------------------------------

    updated_rows = 0

    print("\nUPDATING TEST CASES")
    print("-" * 80)

    for row_num in range(
        header_row + 1,
        ws.max_row + 1
    ):

        tc_value = ws.cell(
            row=row_num,
            column=col_no
        ).value

        tc_id = normalize_tc_id(tc_value)

        if not tc_id:
            continue

        if tc_id not in lookup:
            continue

        result = lookup[tc_id]["result"]

        cr_number = lookup[tc_id]["issue"]

        # Update only the correct result column
        ws.cell(
            row=row_num,
            column=col_result
        ).value = result

        # Update Comment/Comments only if column exists
        if col_comment is not None:

            if result == "FAIL":

                ws.cell(
                    row=row_num,
                    column=col_comment
                ).value = cr_number

            else:

                ws.cell(
                    row=row_num,
                    column=col_comment
                ).value = ""

        updated_rows += 1

        if result == "FAIL":

            print(
                "UPDATED -> TC={} | RESULT={} | CR={}".format(
                    tc_id,
                    result,
                    cr_number
                )
            )

    total_updated_rows += updated_rows

    print("\nRows Updated in {} : {}".format(
        target_sheet,
        updated_rows
    ))
# ==========================================================
# DUPLICATE TEST CASE SUMMARY - EXCEL1 AND EXCEL2
# ==========================================================

from collections import Counter

print("\n" + "=" * 100)
print("DUPLICATE TEST CASE SUMMARY - EXCEL1 AND EXCEL2")
print("=" * 100)

duplicate_summary = []

total_excel1_duplicates = 0
total_excel2_duplicates = 0


# ==========================================================
# PROCESS EACH WORKSHEET FOR DUPLICATES
# ==========================================================

for worksheet_name, target_sheet in worksheet_mapping.items():

    print("\n" + "=" * 100)
    print("CHECKING DUPLICATES FOR :", worksheet_name)
    print("EXCEL2 SHEET            :", target_sheet)
    print("=" * 100)

    # ======================================================
    # EXCEL1 DUPLICATE CHECK
    # ======================================================

    filtered_df = df[
        df["SS TP Worksheet"]
        .astype(str)
        .str.strip()
        .eq(worksheet_name)
    ].copy()

    excel1_records = {}

    for index, row in filtered_df.iterrows():

        tc_id = normalize_tc_id(
            row["SS TP TC ID 4.3.1"]
        )

        if not tc_id:
            continue

        result = row["Result Cumulative"]

        issue = row.get("Issues Cumulative", "")

        if pd.isna(result):
            result = "NT"

        if pd.isna(issue):
            issue = ""

        record = {
            "row": index + 2,
            "result": str(result).strip(),
            "issue": str(issue).strip()
        }

        excel1_records.setdefault(tc_id, []).append(record)

    excel1_duplicates = {
        tc_id: records
        for tc_id, records in excel1_records.items()
        if len(records) > 1
    }

    print("\nEXCEL1 DUPLICATE TEST CASES")
    print("-" * 100)

    if not excel1_duplicates:

        print("No duplicate test cases found in Excel1")

    else:

        for tc_id, records in excel1_duplicates.items():

            total_excel1_duplicates += 1

            print(
                "\nTC ID: {} | Occurrences: {}".format(
                    tc_id,
                    len(records)
                )
            )

            for record in records:

                print(
                    "Row: {} | Result: {} | CR: {}".format(
                        record["row"],
                        record["result"],
                        record["issue"]
                    )
                )

                duplicate_summary.append({
                    "Excel": "Excel1",
                    "Worksheet": worksheet_name,
                    "TC ID": tc_id,
                    "Occurrences": len(records),
                    "Excel Row": record["row"],
                    "Test Case": "",
                    "Result": record["result"],
                    "CR / Comments": record["issue"]
                })

    # ======================================================
    # EXCEL2 DUPLICATE CHECK
    # ======================================================

    if target_sheet not in wb.sheetnames:

        print("\nExcel2 sheet not found :", target_sheet)
        continue

    ws = wb[target_sheet]

    expected_result_column = result_column_mapping.get(
        worksheet_name,
        "Test Result"
    )

    header_row = None
    col_no = None
    col_testcase = None
    col_result = None
    col_comment = None

    # ======================================================
    # FIND HEADER ROW AND REQUIRED COLUMNS
    # ======================================================

    for row_num in range(1, min(ws.max_row, 50) + 1):

        row_headers = {}

        for col_num in range(1, ws.max_column + 1):

            value = ws.cell(
                row=row_num,
                column=col_num
            ).value

            header = normalize_header(value)

            if header:
                row_headers[header] = col_num

        if "NO" in row_headers:

            header_row = row_num

            col_no = row_headers["NO"]

            col_testcase = row_headers.get("TEST CASES")

            col_result = row_headers.get(
                normalize_header(expected_result_column)
            )

            col_comment = row_headers.get("COMMENT")

            if col_comment is None:
                col_comment = row_headers.get("COMMENTS")

            break

    if header_row is None:

        print("\nUnable to find 'No' header in Excel2")
        continue

    # ======================================================
    # COLLECT EXCEL2 TEST CASES
    # ======================================================

    excel2_records = {}

    for row_num in range(
        header_row + 1,
        ws.max_row + 1
    ):

        tc_value = ws.cell(
            row=row_num,
            column=col_no
        ).value

        tc_id = normalize_tc_id(tc_value)

        if not tc_id:
            continue

        testcase_name = ""

        if col_testcase is not None:

            testcase_name = ws.cell(
                row=row_num,
                column=col_testcase
            ).value

        result = ""

        if col_result is not None:

            result = ws.cell(
                row=row_num,
                column=col_result
            ).value

        comment = ""

        if col_comment is not None:

            comment = ws.cell(
                row=row_num,
                column=col_comment
            ).value

        record = {
            "row": row_num,
            "testcase": testcase_name,
            "result": result,
            "comment": comment
        }

        excel2_records.setdefault(tc_id, []).append(record)

    excel2_duplicates = {
        tc_id: records
        for tc_id, records in excel2_records.items()
        if len(records) > 1
    }

    print("\nEXCEL2 DUPLICATE TEST CASES")
    print("-" * 100)

    if not excel2_duplicates:

        print("No duplicate test cases found in Excel2")

    else:

        for tc_id, records in excel2_duplicates.items():

            total_excel2_duplicates += 1

            print(
                "\nTC ID: {} | Occurrences: {}".format(
                    tc_id,
                    len(records)
                )
            )

            for record in records:

                print(
                    "Row: {} | Test Case: {} | Result: {} | Comment: {}".format(
                        record["row"],
                        record["testcase"],
                        record["result"],
                        record["comment"]
                    )
                )

                duplicate_summary.append({
                    "Excel": "Excel2",
                    "Worksheet": target_sheet,
                    "TC ID": tc_id,
                    "Occurrences": len(records),
                    "Excel Row": record["row"],
                    "Test Case": record["testcase"],
                    "Result": record["result"],
                    "CR / Comments": record["comment"]
                })


# ==========================================================
# FINAL DUPLICATE SUMMARY
# ==========================================================

print("\n" + "=" * 100)
print("FINAL DUPLICATE SUMMARY")
print("=" * 100)

print("Excel1 Duplicate TC IDs :", total_excel1_duplicates)
print("Excel2 Duplicate TC IDs :", total_excel2_duplicates)

print("=" * 100)


# ==========================================================
# SAVE DUPLICATE SUMMARY TO EXCEL
# ==========================================================

if duplicate_summary:

    duplicate_df = pd.DataFrame(duplicate_summary)

    duplicate_excel = "Duplicate_Test_Cases_Summary.xlsx"

    with pd.ExcelWriter(
        duplicate_excel,
        engine="openpyxl"
    ) as writer:

        # All duplicate cases
        duplicate_df.to_excel(
            writer,
            sheet_name="All Duplicates",
            index=False
        )

        # Excel1 duplicate cases
        excel1_duplicates_df = duplicate_df[
            duplicate_df["Excel"] == "Excel1"
        ]

        excel1_duplicates_df.to_excel(
            writer,
            sheet_name="Excel1 Duplicates",
            index=False
        )

        # Excel2 duplicate cases
        excel2_duplicates_df = duplicate_df[
            duplicate_df["Excel"] == "Excel2"
        ]

        excel2_duplicates_df.to_excel(
            writer,
            sheet_name="Excel2 Duplicates",
            index=False
        )

    print("\nDuplicate Summary Excel Created Successfully")
    print("File :", duplicate_excel)

else:

    print("\nNo duplicate test cases found in Excel1 or Excel2")
# ==========================================================
# SAVE CHANGES DIRECTLY TO EXCEL2
# ==========================================================

try:

    wb.save(excel2)

except PermissionError:

    print("\nERROR: Unable to save Excel2.")
    print("Please close the Samsung workbook in Excel and run again.")
    raise


# ==========================================================
# FINAL SUMMARY
# ==========================================================

print("\n" + "=" * 80)
print("UPDATE COMPLETED SUCCESSFULLY")
print("=" * 80)

print("Total Rows Updated :", total_updated_rows)
print("Updated File       :", excel2)

print("=" * 80)
