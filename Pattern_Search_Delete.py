import os
import fnmatch
import argparse


def delete_files_by_patterns(root_dir, patterns):
    """
    Recursively search for files whose names match any of `patterns`
    under `root_dir` and delete them.

    Parameters:
        root_dir (str): Path to the directory where search should start.
        patterns (list[str]): Filename patterns, e.g. ['*.log', 'temp_*'].
    """
    print(f"Scanning in: {root_dir}")
    print(f"Using patterns: {patterns}")
    print("-" * 40)

    matches_found = 0

    for current_path, dirs, files in os.walk(root_dir):
        for fname in files:
            if any(fnmatch.fnmatch(fname, p) for p in patterns):
                full_path = os.path.join(current_path, fname)
                matches_found += 1
                print(f"Deleting: {full_path}")
                try:
                    os.remove(full_path)
                except Exception as e:
                    print(f"  Failed to delete {full_path}: {e}")

    print("-" * 40)
    print(f"Total matching files processed: {matches_found}")
    print("Deletion pass complete.")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Recursively delete files matching patterns under a folder."
    )
    parser.add_argument(
        "folder",
        help="Root folder to start scanning from.",
    )
    parser.add_argument(
        "patterns",
        nargs="+",
        help="One or more filename patterns (e.g. '*.log' 'temp_*').",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    root_dir = args.folder
    patterns = args.patterns

    if not os.path.isdir(root_dir):
        print(f"Error: '{root_dir}' is not a valid directory.")
        raise SystemExit(1)

    delete_files_by_patterns(root_dir, patterns)