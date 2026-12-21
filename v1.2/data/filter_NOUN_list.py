import csv
import re
from pathlib import Path

source = Path("data/noun_suggestions.csv")
output = Path("data/term_review_flags.csv")

flags = []

with source.open(encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        word = row["word"].strip()
        reasons = []

        # Very short terms are often abbreviations or catalog codes
        if len(word) <= 3:
            reasons.append("very_short")

        # Mixed letters and numbers
        if re.search(r"[a-zA-Z]", word) and re.search(r"\d", word):
            reasons.append("letters_and_numbers")

        # Punctuation or unusual characters
        if re.search(r"[^a-zA-Z0-9'-]", word):
            reasons.append("unusual_characters")

        # Long strings with no vowels can be codes or abbreviations
        if len(word) >= 3 and not re.search(r"[aeiouy]", word):
            reasons.append("no_vowels")

        # Flag likely abbreviations, including lowercase ones like ddw
        if word.isalpha() and 2 <= len(word) <= 5:
            reasons.append("possible_abbreviation")

        if reasons:
            flags.append({
                "word": word,
                "frequency": row["frequency"],
                "fields": row["fields"],
                "examples": row["examples"],
                "review_reason": "; ".join(reasons)
            })

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "word", "frequency", "fields",
            "examples", "review_reason"
        ]
    )
    writer.writeheader()
    writer.writerows(flags)

print(f"Flagged {len(flags)} terms.")
print(f"Saved to: {output}")