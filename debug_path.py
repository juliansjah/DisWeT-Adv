
import os
import sys

print(f"Current Working Directory: {os.getcwd()}")
print("\nFiles in current directory:")
for f in os.listdir():
    print(f"'{f}' (len={len(f)})")

target_file = "Input Data Konsumsi 2006_2025.xlsx"
if os.path.exists(target_file):
    print(f"\n[OK] File '{target_file}' exists.")
else:
    print(f"\n[FAIL] File '{target_file}' NOT found.")
    # Try to find close matches
    import difflib
    matches = difflib.get_close_matches(target_file, os.listdir())
    if matches:
        print(f"Did you mean: {matches}?")
