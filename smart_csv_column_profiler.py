"""Smart CSV Column Profiler - pure stdlib demo."""
import csv
import io
import statistics
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

SAMPLE_CSV = """student,age,score,grade,passed,joined,city
Aarav,16,92.5,A,true,2026-01-12,Jaipur
Meera,15,88.0,A,true,2026-01-15,Udaipur
Kabir,17,74.5,B,true,2026-02-01,Jaipur
Zoya,16,,C,false,2026-02-10,Kota
Rohan,15,91.0,A,true,2026-02-18,Jaipur
Isha,16,67.5,C,false,2026-03-02,Udaipur
Dev,17,85.5,B,true,2026-03-09,Ajmer
Anaya,15,95.0,A,true,2026-03-15,Jaipur
Vihaan,16,58.0,D,false,2026-03-21,Kota
Sara,17,79.5,B,true,2026-04-01,Udaipur
"""


def infer_value_type(value):
    text = value.strip()
    if text.lower() in ("true", "false"):
        return "bool"
    try:
        int(text)
        return "int"
    except ValueError:
        pass
    try:
        float(text)
        return "float"
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M"):
        try:
            datetime.strptime(text, fmt)
            return "date"
        except ValueError:
            continue
    return "text"


@dataclass
class ColumnProfile:
    name: str
    values: list = field(default_factory=list)

    @property
    def total(self):
        return len(self.values)

    @property
    def present(self):
        return [v for v in self.values if v.strip() != ""]

    @property
    def missing(self):
        return self.total - len(self.present)

    @property
    def missing_pct(self):
        return self.missing / self.total * 100 if self.total else 0.0

    @property
    def unique_count(self):
        return len(set(self.present))

    @property
    def inferred_type(self):
        if not self.present:
            return "empty"
        types = Counter(infer_value_type(v) for v in self.present)
        dominant, count = types.most_common(1)[0]
        if dominant == "int" and types.get("float"):
            return "float"
        if count / len(self.present) < 0.8:
            return "mixed"
        return dominant

    def numeric_values(self):
        numbers = []
        for value in self.present:
            try:
                numbers.append(float(value))
            except ValueError:
                pass
        return numbers

    def numeric_stats(self):
        numbers = self.numeric_values()
        if not numbers:
            return None
        return {
            "min": min(numbers), "max": max(numbers),
            "mean": round(statistics.mean(numbers), 2),
            "median": statistics.median(numbers),
            "stdev": round(statistics.pstdev(numbers), 2) if len(numbers) > 1 else 0.0,
        }

    def top_values(self, count=3):
        return Counter(self.present).most_common(count)

    def quality_flags(self):
        flags = []
        if self.missing_pct > 0:
            flags.append(f"{self.missing_pct:.0f}% missing")
        if self.unique_count == 1 and self.total > 1:
            flags.append("constant column")
        if self.inferred_type == "mixed":
            flags.append("mixed types")
        if self.total and self.unique_count == self.total:
            flags.append("all unique (possible ID)")
        return flags


class CsvProfiler:
    def __init__(self, csv_text):
        reader = csv.DictReader(io.StringIO(csv_text))
        self.columns = [ColumnProfile(name) for name in reader.fieldnames]
        self.row_count = 0
        for row in reader:
            self.row_count += 1
            for column in self.columns:
                column.values.append(row[column.name] or "")

    def profile_lines(self):
        lines = [f"Rows: {self.row_count}, Columns: {len(self.columns)}"]
        for col in self.columns:
            lines.append(f"\n{col.name}  [{col.inferred_type}]  "
                         f"unique={col.unique_count}  missing={col.missing}")
            stats = col.numeric_stats()
            if stats and col.inferred_type in ("int", "float"):
                lines.append(f"   min={stats['min']} max={stats['max']} mean={stats['mean']} "
                             f"median={stats['median']} stdev={stats['stdev']}")
            tops = ", ".join(f"{value} x{count}" for value, count in col.top_values())
            lines.append(f"   top: {tops}")
            flags = col.quality_flags()
            if flags:
                lines.append(f"   flags: {'; '.join(flags)}")
        return lines


def main():
    profiler = CsvProfiler(SAMPLE_CSV)
    print("=== CSV Column Profiler ===")
    for line in profiler.profile_lines():
        print(line)
    numeric = [c for c in profiler.columns if c.inferred_type in ("int", "float")]
    print(f"\nNumeric columns: {', '.join(c.name for c in numeric)}")
    flagged = [c.name for c in profiler.columns if c.quality_flags()]
    print(f"Columns needing attention: {', '.join(flagged) if flagged else 'none'}")


if __name__ == "__main__":
    main()
