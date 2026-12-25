# Step 7: conference paper

Target: FiCloud 2027, full paper, at most 8 pages in the IEEE two-column template, due 10 March 2027.

| Path | Contents |
|---|---|
| `v1/Paper_v1.pdf` | The paper |
| `v1/main.tex`, `v1/refs.bib` | Text and references |
| `v1/make_figures.py` | Draws the figures and result tables from `step4-build/results` |
| `v1/check_numbers.py` | Compares the numbers in the text with the result files |

Build: `python make_figures.py`, `python check_numbers.py`, then `latexmk -pdf main.tex`.

Before submission: fill in the authors, guide and college; check the AI statement in the acknowledgment; repeat the literature search.
