# OCR for legal document review

**AI Engineer · Singapore law firm · Remote · April 2026 to present**

I work on a document pipeline that turns scanned reports and receipts into editable Word drafts. One of the most important design decisions is what to do when a page is legible enough to identify a receipt, but the amount is unreadable.

## Keeping a missing amount visible

Suppose a packet contains two receipts. One shows 120.00 and the other has a smudged total. If the second receipt disappears during extraction, a draft can look complete while understating the expense.

In our workflow, the second receipt keeps its own entry. The draft can show the known amount and flag the missing one for staff. When staff retry extraction on the same document, a successful read fills in that entry.

| Illustrative input | What the reviewer sees |
| --- | --- |
| First receipt shows 120.00 | One recorded amount |
| Second receipt has an unreadable amount | 120.00 known, one amount awaiting review |
| Retry reads 35.00 | Two amounts totaling 155.00 |
| Same record retried again | Still two amounts totaling 155.00 |

This example uses invented values. A later extraction that fails to read a previously recorded amount must also leave the earlier value intact.

## From scan to draft

I work across the Python API and background workers. Documents arrive in Amazon S3. Workers use SQS to coordinate OCR jobs with Amazon Textract. The pipeline preserves page boundaries so staff can locate the source of a proposed field.

A language model proposes structured values from the OCR text. Validation checks for missing evidence, conflicting identities and incomplete amounts. Staff can review or correct those values before relying on the draft. The document service assembles the reviewed information into editable Word templates.

This separation matters for dates, too. A scanner can read a print timestamp perfectly. A reviewer still needs to know whether the timestamp is the date the letter was issued.

## How I test the workflow

I use regression cases for duplicate events, partial extraction, identity conflicts and missing evidence. I also replay saved OCR responses through the document generator and inspect rendered drafts. Replaying a fixed input makes changes to extraction and formatting easier to isolate. It leaves two separate questions for review. Did OCR read the source correctly, and did the extracted value belong in this field?

**Tools** · Python, FastAPI, SQLAlchemy, PostgreSQL, Amazon S3, SQS, Textract, python-docx and docxtpl.

This overview describes my engineering experience. All source documents, templates, internal code and review records stay private.
