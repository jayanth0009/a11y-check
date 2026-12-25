import unittest
from pathlib import Path

from a11ycheck.dom import parse
from a11ycheck.rules import check_html


def ids(html):
    return [finding.rule.id for finding in check_html(html)]


PAGE = """<!doctype html><html lang="en"><head><title>T</title></head><body>{}</body></html>"""


class ParserTest(unittest.TestCase):
    def test_line_numbers_are_kept(self):
        root = parse("<div>\n<img src=x>\n</div>")
        image = root.find_all("img")[0]
        self.assertEqual(image.line, 2)

    def test_text_content_is_joined(self):
        root = parse("<p>one <b>two</b> three</p>")
        self.assertEqual(root.find_all("p")[0].text_content(), "one two three")

    def test_void_elements_do_not_swallow_siblings(self):
        root = parse("<div><img src=x><p>after</p></div>")
        self.assertEqual(len(root.find_all("p")), 1)


class ImageAltTest(unittest.TestCase):
    def test_missing_alt_is_an_error(self):
        self.assertIn("img-alt", ids(PAGE.format('<img src="a.jpg">')))

    def test_empty_alt_is_allowed(self):
        self.assertNotIn("img-alt", ids(PAGE.format('<img src="a.jpg" alt="">')))


class DocumentTest(unittest.TestCase):
    def test_missing_lang(self):
        self.assertIn("html-lang", ids('<html><head><title>T</title></head><body></body></html>'))

    def test_lang_present(self):
        self.assertNotIn("html-lang", ids(PAGE.format("")))

    def test_missing_title(self):
        self.assertIn("page-title", ids('<html lang="en"><head></head><body></body></html>'))

    def test_empty_title(self):
        self.assertIn("page-title", ids('<html lang="en"><head><title> </title></head><body></body></html>'))


class FormLabelTest(unittest.TestCase):
    def test_unlabelled_input(self):
        self.assertIn("form-label", ids(PAGE.format('<input type="email" name="email">')))

    def test_label_for_is_enough(self):
        page = PAGE.format('<label for="e">Email</label><input id="e" type="email">')
        self.assertNotIn("form-label", ids(page))

    def test_wrapping_label_is_enough(self):
        self.assertNotIn("form-label", ids(PAGE.format('<label>Email <input type="email"></label>')))

    def test_aria_label_is_enough(self):
        self.assertNotIn("form-label", ids(PAGE.format('<input type="email" aria-label="Email">')))

    def test_hidden_inputs_are_ignored(self):
        self.assertNotIn("form-label", ids(PAGE.format('<input type="hidden" name="s" value="1">')))

    def test_select_is_checked_too(self):
        self.assertIn("form-label", ids(PAGE.format("<select><option>a</option></select>")))


class ButtonAndLinkTest(unittest.TestCase):
    def test_icon_only_button(self):
        self.assertIn("button-name", ids(PAGE.format('<button><svg></svg></button>')))

    def test_button_with_aria_label(self):
        self.assertNotIn("button-name", ids(PAGE.format('<button aria-label="Send"><svg></svg></button>')))

    def test_button_with_text(self):
        self.assertNotIn("button-name", ids(PAGE.format("<button>Send</button>")))

    def test_generic_link_text(self):
        self.assertIn("link-text", ids(PAGE.format('<a href="/p">click here</a>')))

    def test_empty_link(self):
        self.assertIn("link-text", ids(PAGE.format('<a href="/p"></a>')))

    def test_descriptive_link(self):
        self.assertNotIn("link-text", ids(PAGE.format('<a href="/p">See the pricing table</a>')))

    def test_link_with_aria_label(self):
        self.assertNotIn("link-text", ids(PAGE.format('<a href="/p" aria-label="Pricing"><svg></svg></a>')))


class StructureTest(unittest.TestCase):
    def test_heading_skip(self):
        self.assertIn("heading-skip", ids(PAGE.format("<h1>a</h1><h3>b</h3>")))

    def test_heading_order_is_fine(self):
        self.assertNotIn("heading-skip", ids(PAGE.format("<h1>a</h1><h2>b</h2><h3>c</h3>")))

    def test_duplicate_id_reported_once_per_extra(self):
        page = PAGE.format('<div id="x"></div><div id="x"></div><div id="x"></div>')
        self.assertEqual(ids(page).count("duplicate-id"), 2)

    def test_positive_tabindex(self):
        self.assertIn("positive-tabindex", ids(PAGE.format('<div tabindex="3"></div>')))

    def test_zero_tabindex_is_fine(self):
        self.assertNotIn("positive-tabindex", ids(PAGE.format('<div tabindex="0"></div>')))


class ExamplePagesTest(unittest.TestCase):
    root = Path(__file__).resolve().parent.parent / "examples"

    def test_bad_page_reports_ten_findings(self):
        findings = check_html((self.root / "bad.html").read_text(), "bad.html")
        self.assertEqual(len(findings), 10)
        self.assertEqual(len({finding.rule.id for finding in findings}), 9)

    def test_good_page_is_clean(self):
        findings = check_html((self.root / "good.html").read_text(), "good.html")
        self.assertEqual(findings, [], [f"{f.rule.id}:{f.line}" for f in findings])

    def test_findings_carry_a_snippet(self):
        findings = check_html((self.root / "bad.html").read_text(), "bad.html")
        self.assertTrue(all(finding.snippet for finding in findings))


if __name__ == "__main__":
    unittest.main()
