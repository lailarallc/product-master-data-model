"""Static checks on the model artifacts: the DDL in sql/ and the page in site/src.

Stdlib only (python -m unittest discover tests). No database: the DDL is
read as text, never applied.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
SITE_SRC = ROOT / "site" / "src"

# Hero SKU CHP-0009 barcodes, as documented in sql/dim_products_extended.sql.
HERO_UPC = "614140000907"
HERO_CASE_GTIN14 = "10614140000904"

# Digit strings that are deliberately not whole GTINs. The DDL comment in
# dim_gtin_assignments.sql quotes the GTIN-14 body (company prefix + item
# reference, zero-padded) before its check digit is recomputed.
NOT_A_GTIN = {"061414000090"}

# GTIN-8, -12, -13 and -14 written as bare digit runs.
GTIN_LITERAL = re.compile(r"(?<!\d)(\d{8}|\d{12,14})(?!\d)")


def gs1_check_digit_ok(code: str) -> bool:
    """GS1 mod-10: weights 3,1,3,... from the digit left of the check digit."""
    digits = [int(c) for c in code]
    body = reversed(digits[:-1])
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(body))
    return (10 - total % 10) % 10 == digits[-1]


def ddl_code(name: str) -> str:
    """The DDL file with -- line comments removed (the sql/ files use no /* */)."""
    ddl = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    return "\n".join(line.split("--", 1)[0] for line in ddl.splitlines())


def source_files() -> list[Path]:
    files = sorted(SQL_DIR.glob("*.sql"))
    files += sorted(p for p in SITE_SRC.rglob("*") if p.suffix in {".astro", ".ts"})
    return files


class GS1CheckDigitTests(unittest.TestCase):
    def test_check_digit_helper_accepts_valid_and_rejects_altered_codes(self):
        self.assertTrue(gs1_check_digit_ok(HERO_UPC))
        self.assertTrue(gs1_check_digit_ok(HERO_CASE_GTIN14))
        self.assertFalse(gs1_check_digit_ok("614140000908"))
        self.assertFalse(gs1_check_digit_ok("10614140000905"))

    def test_every_gtin_literal_in_sql_and_site_has_a_valid_check_digit(self):
        found = 0
        for path in source_files():
            for code in GTIN_LITERAL.findall(path.read_text(encoding="utf-8")):
                if code in NOT_A_GTIN:
                    continue
                found += 1
                with self.subTest(file=path.relative_to(ROOT).as_posix(), gtin=code):
                    self.assertTrue(gs1_check_digit_ok(code), "bad GS1 check digit")
        self.assertGreater(found, 0, "no GTIN literals found; the scan is broken")

    def test_case_gtin14_embeds_the_each_upc_item_reference(self):
        # Indicator digit + zero-padded GTIN-12 body (company prefix + item
        # reference) + recomputed check digit.
        self.assertEqual(HERO_CASE_GTIN14[1:13], ("0" + HERO_UPC)[:12])

    def test_hero_gtins_are_the_ones_the_ddl_documents(self):
        # Ties the constants above to the artifacts, so the embed test cannot
        # pass on a pair the DDL no longer carries.
        for name in ("dim_products_extended", "dim_gtin_assignments"):
            ddl = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
            with self.subTest(file=f"sql/{name}.sql"):
                self.assertIn(HERO_UPC, ddl, "hero each UPC missing from DDL")
                self.assertIn(HERO_CASE_GTIN14, ddl, "hero case GTIN-14 missing from DDL")


class DDLShapeTests(unittest.TestCase):
    def test_composite_fk_to_packaging_levels_is_table_level_only(self):
        # Regression: a column-level REFERENCES dim_packaging_levels (sku,
        # packaging_level) is invalid Postgres (2026-06-13 audit). The composite
        # FK must stay a table constraint.
        code = ddl_code("dim_gtin_assignments")
        self.assertRegex(
            code,
            r"FOREIGN KEY \(sku, packaging_level\)\s+REFERENCES dim_packaging_levels \(sku, packaging_level\)",
        )
        self.assertEqual(code.count("REFERENCES dim_packaging_levels"), 1)

    def test_every_satellite_table_keys_on_sku_from_dim_products(self):
        for name in ("dim_packaging_levels", "dim_gtin_assignments", "dim_retailer_attributes"):
            with self.subTest(table=name):
                block = re.search(
                    rf"CREATE TABLE {name} \((.*?)\n\);", ddl_code(name), re.S
                )
                self.assertIsNotNone(block, f"no CREATE TABLE {name} block")
                body = block.group(1)
                self.assertRegex(
                    body,
                    r"sku\s+TEXT\s+NOT NULL\s+REFERENCES dim_products\s*\(sku\)",
                    f"{name}.sku must reference dim_products",
                )
                self.assertRegex(body, r"PRIMARY KEY\s*\(sku,", f"{name} PK must lead with sku")


if __name__ == "__main__":
    unittest.main()
