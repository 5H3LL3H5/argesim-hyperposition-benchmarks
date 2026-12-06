"""Regression tests for WP-M9-01B (Band I pendulum opening hook & cross-edition harmony)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read_ascii(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="ascii")


class TestPrefacePendulumHook(unittest.TestCase):
    def test_band1_preface_opens_with_nonlinear_pendulum_not_federwagen(self) -> None:
        text = _read_ascii("book/canonical/band1/00_frontmatter.tex")
        marker = "\\label{sec:band1_vorwort}"
        start = text.index(marker) + len(marker)
        end = text.index("\\begin{enumerate}", start)
        opening = text[start:end]

        self.assertNotIn("Federwagen", opening)
        for required_token in (
            "Pendel",
            "5^\\circ",
            "60^\\circ",
            "2{,}006\\unit{s}",
            "2{,}007\\unit{s}",
            "2{,}153\\unit{s}",
            "\\sin\\varphi = 0",
            "elliptische Integral",
            "K\\bigl(\\sin(\\varphi_0/2)\\bigr)",
            "Diskretisierung",
            "Modellfehler",
            "Diskretisierungsfehler",
            "Verifikation",
            "Validierung",
            "Feder-Masse-D\\\"ampfer",
        ):
            self.assertIn(required_token, opening)

        # Preserve three guiding questions
        for question in (
            "Was wollen wir wissen?",
            "Wo entsteht die Abweichung?",
            "Woran erkennen wir eine belastbare Entscheidung?",
        ):
            self.assertIn(question, text)

        # Table 1 aligns LB-04 with Vorwort and LB-01 with Ch I.2/I.4/I.5
        self.assertIn("LB-04 & Mechanisches / Stiftpendel & Vorwort-Einstieg", text)
        self.assertIn("LB-01 & Feder-Masse-D\\\"ampfer & Impuls-/Energiebilanz", text)

    def test_ch02_and_ch05_retain_lb01_federwagen_thread(self) -> None:
        ch02 = _read_ascii("book/canonical/band1/ch02_phaenomene_zu_modellen.tex")
        ch05 = _read_ascii("book/canonical/band1/ch05_ode_explizit.tex")

        self.assertIn("subsec:I_2_lb01", ch02)
        self.assertIn("Feder-Masse-D\\\"ampfer", ch02)
        self.assertIn("Federwagen", ch02)

        self.assertIn("Federwagen (LB-01", ch05)
        self.assertIn("tab:I_5_energie", ch05)
        self.assertIn("fig:I_05b", ch05)

    def test_cross_edition_wrappers_and_ch34_consistent(self) -> None:
        for rel_path in (
            "book/canonical/band2/00_frontmatter.tex",
            "book/canonical/band3/00_frontmatter.tex",
            "book/masters/gesamtausgabe.tex",
            "book/masters/band1_grundlagen.tex",
            "book/masters/band2_solvertechnik.tex",
            "book/masters/band3_anwendungen.tex",
        ):
            content = _read_ascii(rel_path)
            self.assertNotIn("Federwagen", content, rel_path)

        ch01 = _read_ascii("book/canonical/band1/ch01_motivation_modellierung.tex")
        self.assertIn("im Vorwort eingef\\\"uhrte", ch01)
        self.assertIn("\\sin(\\varphi_0/2)", ch01)

        ch34 = _read_ascii("book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex")
        ch34_opening = ch34.split("\\end{leitfrage}")[0]
        self.assertIn("\\volref[Vorwort]{I}{sec:band1_vorwort}", ch34_opening)
        self.assertIn("Ein-Meter-Pendel", ch34_opening)
        self.assertIn("subsec:I_5_stabilitaet_ausblick", ch34_opening)
        self.assertNotIn("gewann ein einfacher Federwagen", ch34_opening)

    def test_leitbeispiele_lb01_and_lb04_harmonized(self) -> None:
        lb01 = json.loads(_read_ascii("docs/quality/didactic_excellence/leitbeispiele/LB-01.json"))
        lb04 = json.loads(_read_ascii("docs/quality/didactic_excellence/leitbeispiele/LB-04.json"))

        self.assertNotIn(
            "sec:band1_vorwort",
            " ".join(lb01["book_section_references"]),
        )
        self.assertIn(
            "band1/00_frontmatter.tex (tab:band1_leitbeispiele)",
            lb01["book_section_references"],
        )
        self.assertNotIn("band1/00_frontmatter.tex", lb01["model_variants"][0]["where_used"])

        self.assertIn(
            "band1/00_frontmatter.tex (sec:band1_vorwort, tab:band1_leitbeispiele)",
            lb04["book_section_references"],
        )
        self.assertIn("band1/00_frontmatter.tex", lb04["model_variants"][0]["where_used"])
        self.assertIn("5 deg", lb04["physical_description"])
        self.assertIn("60 deg", lb04["physical_description"])


if __name__ == "__main__":
    unittest.main()
