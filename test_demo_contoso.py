import shutil
import tempfile
import unittest
from pathlib import Path

from apply_arcs import read, write
from demo_contoso import walkthrough

BOOK = Path(__file__).with_name('book')


class ContosoWalkthroughTest(unittest.TestCase):
    def test_committed_book_tells_the_story(self):
        story = walkthrough(BOOK)
        for evidence in ('Contoso Ltd', 'contoso.example.com', 'Quarterly review',
                         'INV-100754', '86000 USD', '2026-06-10', 'case 1330',
                         'we will not pay the invoice due June 10 until the export is fixed',
                         'Contoso Ltd is withholding invoice INV-100754 over support case 1330.'):
            self.assertIn(evidence, story)

    def test_competing_withholding_case_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / 'book'
            shutil.copytree(BOOK, book)
            name = 'support/cases.csv'
            rows = read(book, name)
            case = next(row for row in rows if row['source_id'] == '1330')
            write(book, name, [*rows, dict(case, source_id='9999')])
            with self.assertRaisesRegex(AssertionError, 'found 2'):
                walkthrough(book)

    def test_changed_evidence_does_not_prove_the_story(self):
        for table, field, before, after in (
            ('crm/accounts', 'name', 'Contoso Ltd', 'Other Ltd'),
            ('crm/emails', 'subject', 'Quarterly review', 'Other'),
            ('crm/emails', 'direction', 'outbound', 'inbound'),
            ('billing/invoices', 'number', 'INV-100754', 'INV-100999'),
            ('billing/invoices', 'status', 'open', 'paid'),
            ('billing/invoices', 'amount_due', '86000', '0'),
            ('billing/invoices', 'amount_paid', '0', '86000'),
            ('billing/invoices', 'due_on', '2026-06-10', '2026-06-11'),
            ('support/cases', 'account_key', 'contoso.example.com', 'other.example.com'),
            ('support/cases', 'status', 'open', 'resolved'),
            ('support/cases', 'body', 'we will not pay', 'we will pay'),
        ):
            with self.subTest(table=table, field=field), tempfile.TemporaryDirectory() as tmp:
                book = Path(tmp) / 'book'
                shutil.copytree(BOOK, book)
                name = table + '.csv'
                rows = read(book, name)
                for row in rows:
                    if row['account_key'] == 'contoso.example.com':
                        row[field] = row[field].replace(before, after)
                write(book, name, rows)
                with self.assertRaises(AssertionError):
                    walkthrough(book)
