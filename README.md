# a11y-check

**Problem:** accessibility bugs are cheap to fix when they are caught on the page you just wrote and expensive when a screen-reader user finds them in production. This checks HTML files for nine of the mistakes that are visible in the source, points at the line, and fails a build when an error-level one appears.

![Accessibility report](docs/report.png)

That report is the real output on the two example pages in this repo: `examples/bad.html` has ten findings across all nine rules, `examples/good.html` has none.

## What it does

- Parses HTML with the standard library, keeping the line number of every tag, so a finding is a place in a file and not a lecture.
- Runs nine checks, each with a severity, the WCAG success criterion it maps to, and a one-line fix.
- Prints text, JSON, or a self-contained HTML report.
- Exits non-zero when there is an error-level finding, so it drops into a build step without extra glue.

```bash
python -m a11ycheck examples/                       # text, exit 1 because bad.html has errors
python -m a11ycheck examples/good.html              # clean, exit 0
python -m a11ycheck pages/ --format html --out report.html
python -m a11ycheck pages/ --format json            # for a CI summary
python -m unittest discover -s tests                # 38 tests
```

Python 3.10 or newer. No dependencies.

## What it checks

| rule | severity | WCAG | catches |
| --- | --- | --- | --- |
| `img-alt` | error | 1.1.1 | `<img>` with no `alt` attribute at all. `alt=""` is accepted, because a decorative image should have one. |
| `html-lang` | error | 3.1.1 | `<html>` without `lang`, or with no `<html>` at all |
| `page-title` | error | 2.4.2 | no `<title>`, or an empty one |
| `form-label` | error | 1.3.1, 3.3.2 | `input`, `select` or `textarea` with no `<label for>`, no wrapping label, and no `aria-label` |
| `button-name` | error | 4.1.2 | a button with no text and no `aria-label`, which is what an icon-only button looks like in the source |
| `heading-skip` | warning | 1.3.1 | heading levels that jump, for example `h1` straight to `h3` |
| `link-text` | warning | 2.4.4 | a link with no text, or text like "click here" or "read more" that says nothing about where it goes |
| `duplicate-id` | warning | 4.1.1 | an `id` used more than once, which breaks every label and `aria` reference that points at it |
| `positive-tabindex` | warning | 2.4.3 | `tabindex` greater than zero, which reorders the tab sequence for everyone |

Errors break something for a screen reader. Warnings are judgement calls that usually mean the same thing, so they do not fail the build.

## Design decisions

- **Nine rules, not ninety.** Each rule here fires on broken markup and stays quiet on healthy pages; the test suite asserts that `examples/good.html` produces zero findings. A checker that cries wolf gets turned off, and then it checks nothing.
- **Line numbers, not just counts.** A finding says `examples/bad.html:17` and shows the source line. That is the difference between a report someone acts on and one they close.
- **`alt=""` is not a finding.** A decorative image with an empty alt is correct markup. Flagging it trains people to ignore the rule that matters.
- **Generic link text is a warning.** "Click here" is bad practice, not a guaranteed failure; the link may still be understandable from its context.
- **No colour contrast check.** Contrast needs computed styles from a rendered page, and pretending otherwise would be the kind of plausible wrong answer this tool exists to avoid.

## Limits

- Static analysis of the HTML source only. Nothing runs JavaScript, so anything a framework renders client-side is invisible to it.
- No contrast, no focus order, no screen-reader testing, no ARIA role validation beyond the presence of a name. Passing this is not WCAG conformance and this README will not pretend it is.
- The generic link text list is English-only.
- False negatives are expected: a page can pass and still be unusable with a keyboard. The rules are the ones that are cheap to check and expensive to miss.

## Layout

```
a11ycheck/dom.py      a small DOM built on html.parser, with line numbers
a11ycheck/rules.py    the nine checks, their severities, WCAG references and fixes
a11ycheck/report.py   the HTML report
a11ycheck/cli.py      paths in, text or JSON or HTML out, exit codes
examples/bad.html     a page with ten findings
examples/good.html    the same page fixed, zero findings
tests/                38 tests, standard library only
```
