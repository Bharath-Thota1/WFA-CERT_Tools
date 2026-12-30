import os
import argparse
import zipfile


def zip_file(file_path):
    """
    Create a ZIP archive for the given file in the same directory.

    Returns the zip file path if successful, else None.
    """
    dir_name = os.path.dirname(file_path)
    base_name = os.path.basename(file_path)
    zip_name = base_name + ".zip"
    zip_path = os.path.join(dir_name, zip_name)

    try:
        with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            # arcname makes it appear in the zip without the full directory path
            zf.write(file_path, arcname=base_name)
        return zip_path
    except Exception as e:
        print(f"Failed to zip {file_path}: {e}")
        return None


def process_folder(root_dir, min_size_mb):
    """
    Walk through root_dir, zip files larger than min_size_mb,
    and delete the originals if zipping succeeds.
    """
    size_limit_bytes = min_size_mb * 1024 * 1024

    print(f"Scanning: {root_dir}")
    print(f"Minimum size: {min_size_mb} MB ({size_limit_bytes} bytes)")
    print("-" * 40)

    processed = 0

    for current_path, dirs, files in os.walk(root_dir):
        for fname in files:
            full_path = os.path.join(current_path, fname)
            try:
                size = os.path.getsize(full_path)
            except OSError as e:
                print(f"Skipping {full_path} (cannot get size: {e})")
                continue

            if size > size_limit_bytes:
                processed += 1
                size_mb = size / (1024 * 1024)
                print(f"Found large file ({size_mb:.2f} MB): {full_path}")

                zip_path = zip_file(full_path)
                if zip_path and os.path.exists(zip_path):
                    try:
                        os.remove(full_path)
                        print(f"  Zipped to: {zip_path}")
                        print(f"  Deleted original: {full_path}")
                    except OSError as e:
                        print(f"  Failed to delete original {full_path}: {e}")
                else:
                    print(f"  Skipping deletion (zip not created).")

    print("-" * 40)
    print(f"Total large files processed: {processed}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Zip and remove files larger than a given size under a folder."
    )
    parser.add_argument(
        "folder",
        help="Root folder to start scanning."
    )
    parser.add_argument(
        "--min-size-mb",
        type=float,
        default=100.0,
        help="Minimum file size in MB to zip and delete (default: 100).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    root_dir = args.folder
    min_size_mb = args.min_size_mb

    if not os.path.isdir(root_dir):
        print(f"Error: '{root_dir}' is not a valid directory.")
        raise SystemExit(1)

    if min_size_mb <= 0:
        print("Error: --min-size-mb must be greater than 0.")
        raise SystemExit(1)

    process_folder(root_dir, min_size_mb=min_size_mb)