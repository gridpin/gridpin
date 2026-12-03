"""The CLI's answers to the device test's lines, one JSON object per line: {"q": line, "want": answer or null}, and
one {"reverse": [lat, lon], "want": …} for the nearest address to a point.

   python3 integrations/flutter/tool/device_expected.py <gridpin CLI> <sheet> <out.jsonl>
Used by CI (jobs flutter-android, flutter-ios) to give the app on the device what the host engine answers.
"""
import json
import subprocess
import sys

LINES = [
    "6 Rue Grimaldi Monaco",
    "2 Avenue de la Costa, Monaco",
    "1 rond point du portier monaco",
    "Boulevard des Moulins, Monaco",
    "xyzzy plugh",
    "",
]
POINT = [43.7314, 7.4197]


def main(cli: str, sheet: str, out: str) -> None:
    with open(out, "w", encoding="utf-8") as f:
        for q in LINES:
            text = subprocess.run([cli, "query", sheet, q], capture_output=True, text=True, check=True).stdout.strip()
            want = json.loads(text.splitlines()[0]) if text else None
            f.write(json.dumps({"q": q, "want": want}, ensure_ascii=False) + "\n")
        text = subprocess.run([cli, "reverse", sheet, str(POINT[0]), str(POINT[1])], capture_output=True, text=True,
                              check=True).stdout.strip()
        f.write(json.dumps({"reverse": POINT, "want": json.loads(text.splitlines()[0]) if text else None}) + "\n")
    print(f"device_expected: {len(LINES)} lines written to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
