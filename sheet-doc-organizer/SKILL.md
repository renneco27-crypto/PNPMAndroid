---
name: sheet-doc-organizer
description: Turn uploaded pictures, screenshots, notes, tables, or links into Google Sheets or Google Docs (or edit existing ones by link), and always ask the user where to put ambiguous items instead of guessing.
---

# Sheet & Doc Organizer (Image / Link → Google Sheets & Docs)

Use this skill whenever the user uploads a picture/screenshot, shares text/data, or pastes a Google Sheets / Google Docs / Drive link and wants it organized into a spreadsheet or document.

## Core Workflow

1. **Inspect the Input**:
   - **Image / Photo / Screenshot**: Extract all legible rows, headers, totals, dates, names, or paragraphs. Flag anything blurry, cut off, or ambiguous.
   - **Link / Existing File**: Identify whether the target is a Google Sheet (`gsheets`), Google Doc (`gdocs`), or Drive file (`gdrive`).

2. **Ask Before Guessing (MANDATORY when unsure)**:
   If ANY of the following is unclear, **STOP and ask the user** before creating or modifying anything:
   - **Target file**: Should this go into a **new** Sheet/Doc or an **existing** one (ask for the link/name if not given)?
   - **Exact placement**:
     - For **Google Sheets**: Which **tab/sheet name**, starting **row/column**, or whether to **append** vs. **overwrite**?
     - For **Google Docs**: Which **heading/section**, **top vs. bottom**, or whether to **replace** vs. **append**?
   - **Column / Field mapping**: If extracted fields from a photo don't cleanly match existing headers, show the proposed mapping and ask where each field belongs.
   - **Low-confidence / blurry OCR**: Ask the user to confirm unreadable numbers, dates, or names rather than inventing them.
   - Use `ask_question` when offering concrete choices (e.g., Append to existing tab vs. Create new tab), and keep questions short and specific.

3. **Execute Cleanly**:
   - **Sheets**: Match existing column headers and date/number formats. Never overwrite existing data unless explicitly confirmed.
   - **Docs**: Preserve existing document structure and formatting; insert under the chosen heading.
   - **Summary**: After writing, reply with the exact file name/link, tab/section updated, and number of rows or items added.
