"""Show why Contoso is withholding payment, using the local book only."""

from pathlib import Path

from apply_arcs import one, read


def walkthrough(book):
    if not __debug__:
        raise SystemExit('Run without -O: the walkthrough uses assertions to check its evidence.')
    account = one(read(book, 'crm/accounts.csv'), name='Contoso Ltd')
    key = account['account_key']
    # shortcut: match the seeded quote, use broader text matching for other stories.
    quote = 'we will not pay the invoice due June 10 until the export is fixed.'
    cases = (row for row in read(book, 'support/cases.csv') if quote in row['body'])
    case = one(cases, account_key=key, status='open')
    assert case['source_id'] == '1330', f"Expected case 1330, found {case['source_id']}."
    email = one(read(book, 'crm/emails.csv'), account_key=key, contact_email=case['requester_email'],
                direction='outbound', subject='Quarterly review')

    # The customer names the due date, not the invoice number.
    invoice = one(read(book, 'billing/invoices.csv'), account_key=key, due_on='2026-06-10', status='open')
    assert invoice['number'] == 'INV-100754', 'The June 10 invoice is not INV-100754.'
    assert float(invoice['amount_due']) > 0 and float(invoice['amount_paid']) == 0, 'Expected an unpaid invoice.'

    return '\n'.join((
        f"CRM: {account['name']} ({key}). Sales logged an email to {case['requester_name']} "
        f"on {email['sent_at'][:10]}: {email['subject']}.",
        f"Support: open case {case['source_id']} — {case['subject']}. {case['requester_name']} wrote:",
        f'  “{case["body"]}”',
        f"Billing: {invoice['number']} was due {invoice['due_on']}; {invoice['amount_due']} "
        f"{invoice['currency']} due, {invoice['amount_paid']} paid.",
        f"{account['name']} is withholding invoice {invoice['number']} over support case {case['source_id']}.",
    ))


if __name__ == '__main__':
    print(walkthrough(Path(__file__).with_name('book')))
