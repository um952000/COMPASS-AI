import pdfplumber
import io, base64
from docx import Document
from docx.oxml.ns import qn
from PIL import Image
from retrieval.ollama_client import describe_image

## shared helpers

def chunk_words(text, max_words = 180):
    """Split a string into chunks of max_words words."""

    words = text.split()
    for i in range(0, len(words), max_words):
        piece = ' '.join(words[i:i + max_words])
        if piece.strip():  # Only yield non-empty pieces
            yield piece # yield return the chunk one by one

# rows = [
#     ["Name", "Age", "City"],
#     ["John", "25", "Delhi"],
#     ["Alice", "30", "Mumbai"]
# ]

# This function converts it into:

# | Name | Age | City |
# | --- | --- | --- |
# | John | 25 | Delhi |
# | Alice | 30 | Mumbai |

# def table_to_markdown(rows):
#     if not rows:
#         return ''
#     cleaned = [[cell or '' for cell in row] for row in rows]
#     header = '| ' + ' | '.join(cleaned[0]) + ' |'
#     sep = '| ' + ' | '.join(['---'] * len(cleaned[0])) + ' |'
#     body = '\n'.join('| ' + ' | '.join(row) + ' |' for row in cleaned[1:])
#     return '\n'.join(filter(None, [header, sep, body]))

def clean_cell(text):
    if not text:
        return ''
    # Remove mid-word line breaks (hyphenated wrapping)
    text = text.replace('-\n', '')
    # Replace remaining newlines with a space
    text = text.replace('\n', ' ')
    # Collapse multiple spaces
    text = ' '.join(text.split())
    return text.strip()

def remove_empty_columns(rows):
    """Drop columns that are empty across all rows."""
    if not rows:
        return rows
    num_cols = max(len(row) for row in rows)
    # pad rows to same length first
    padded = [row + [''] * (num_cols - len(row)) for row in rows]
    # find which columns have at least one non-empty value
    keep = [
        i for i in range(num_cols)
        if any(padded[r][i].strip() for r in range(len(padded)))
    ]
    return [[row[i] for i in keep] for row in padded]

def fix_shifted_columns(rows):
    """
    If a row has data in col N+1 but col N is empty,
    shift it left to fill the gap.
    e.g. ['Bangladesh', 'Shakib Al Hasan', '', 'Chandika...']
      → ['Bangladesh', 'Shakib Al Hasan', 'Chandika...']
    """
    fixed = []
    for row in rows:
        # remove empty cells in the middle, keep structure
        cleaned = [cell for cell in row if cell.strip()]
        fixed.append(cleaned)
    return fixed

def table_to_markdown(rows):
    if not rows:
        return ''

    # Step 1 — clean cell text
    cleaned = [[clean_cell(cell) for cell in row] for row in rows]

    # Step 2 — remove fully empty columns
    cleaned = remove_empty_columns(cleaned)

    # Step 3 — normalize all rows to same column count
    if not cleaned:
        return ''
    num_cols = len(cleaned[0])   # header defines the column count
    normalized = []
    for row in cleaned:
        if len(row) < num_cols:
            row = row + [''] * (num_cols - len(row))
        elif len(row) > num_cols:
            row = row[:num_cols]
        normalized.append(row)

    header = '| ' + ' | '.join(normalized[0]) + ' |'
    sep    = '| ' + ' | '.join(['---'] * num_cols) + ' |'
    body   = '\n'.join('| ' + ' | '.join(row) + ' |' for row in normalized[1:])
    return '\n'.join(filter(None, [header, sep, body]))


#Cross page table stitching helpers

def same_column_structure(rows_a,rows_b,tolerance=1):
    if not rows_a or not rows_b:
        return False
    return abs(len(rows_a[0]) - len(rows_b[0])) <= tolerance

#This is commonly used in PDF processing to determine if a table or paragraph continues onto the next page.

#bbox
#A bounding box (rectangle) representing the position of an object on the page.
#bbox = (x0, y0, x1, y1)
# where:
# x0 = left coordinate
# y0 = top coordinate
# x1 = right coordinate
# y1 = bottom coordinate

def fragment_touches_page_bottom(bbox,page_height,margin = 100):
    return (page_height - bbox[3]) <= margin

def fragment_touches_page_top(bbox,margin = 100):
    return bbox[1] <= margin

# zip(row_a, row_b)
# Example:
# row_a = ["Name", "Age"]
# row_b = ["name", "age"]
# creates:
# [
#     ("Name", "name"),
#     ("Age", "age")
# ]
def is_repeated_header(row_a,row_b):
    if(len(row_a) != len(row_b)):
        return False
    return all(
        str(a).strip().lower() == str(b).strip().lower()
        for a, b in zip(row_a, row_b)
    )

# Page 1
# | Name | Age | City |
# |------|-----|------|
# | John | 25  | Delhi |
# | Bob  | 30  | Pune  |
# -------------------- page ends

# Page 2
# | Name | Age | City |
# |------|-----|------|
# | Alice| 22  | Mumbai |
# | Tom  | 28  | Chennai |

# The function merges them into:

# | Name | Age | City |
# | --- | --- | --- |
# | John | 25 | Delhi |
# | Bob | 30 | Pune |
# | Alice | 22 | Mumbai |
# | Tom | 28 | Chennai |

# def stitch_cross_page_tables(all_page_data):
#     """
#     Merges table fragments that span page boundaries.
#     all_page_data: list of dicts with keys:
#         page_num, page_height, tables, text_chunks, image_chunks
#     Each table dict has: rows, bbox
#     Returns a flat list of chunk dicts.
#     """
#     # Mark tail/head candidates
#     for page in all_page_data:
#         for t in page['tables']:
#             t['is_tail'] = fragment_touches_page_bottom(t['bbox'], page['page_height'])
#             t['is_head'] = fragment_touches_page_top(t['bbox'])
 
#     merged_ids = set()
 
#     for i in range(len(all_page_data) - 1):
#         curr = all_page_data[i]
#         nxt  = all_page_data[i + 1]
#         if not curr['tables'] or not nxt['tables']:
#             continue
#         tail = curr['tables'][-1]
#         head = nxt['tables'][0]
#         if not (tail['is_tail'] and head['is_head']):
#             continue
#         if not same_column_structure(tail['rows'], head['rows']):
#             continue
 
#         head_rows = head['rows']
#         if is_repeated_header(tail['rows'][0], head_rows[0]):
#             head_rows = head_rows[1:]
#         tail['rows'].extend(head_rows)
 
#         if 'page_span' not in tail:
#             tail['page_span'] = [curr['page_num'], nxt['page_num']]
#         else:
#             tail['page_span'].append(nxt['page_num'])
 
#         head['merged_into'] = id(tail)
#         merged_ids.add(id(head))

def stitch_cross_page_tables(all_page_data):
    for page in all_page_data:
        for t in page['tables']:
            t['is_tail'] = fragment_touches_page_bottom(t['bbox'], page['page_height'])
            t['is_head'] = fragment_touches_page_top(t['bbox'])

            # ── ADD THIS to see exact bbox values ──
            import logging
            logging.getLogger(__name__).info(
                f"Page {page['page_num']} table bbox={t['bbox']} "
                f"page_height={page['page_height']} "
                f"is_tail={t['is_tail']} is_head={t['is_head']} "
                f"cols={len(t['rows'][0]) if t['rows'] else 0}"
            )
            # ────────────────────────────────────────

    merged_ids = set()

    for i in range(len(all_page_data) - 1):
        curr = all_page_data[i]
        nxt  = all_page_data[i + 1]
        if not curr['tables'] or not nxt['tables']:
            continue
        tail = curr['tables'][-1]
        head = nxt['tables'][0]

        # ── ADD THIS to see why each merge is skipped ──
        import logging
        log = logging.getLogger(__name__)
        log.info(f"Checking merge: page {curr['page_num']} tail→page {nxt['page_num']} head")
        log.info(f"  tail is_tail={tail['is_tail']}  head is_head={head['is_head']}")
        log.info(f"  tail cols={len(tail['rows'][0]) if tail['rows'] else 0}  head cols={len(head['rows'][0]) if head['rows'] else 0}")
        # ───────────────────────────────────────────────

        if not (tail['is_tail'] and head['is_head']):
            continue
        if not same_column_structure(tail['rows'], head['rows']):
            continue

        head_rows = head['rows']
        if is_repeated_header(tail['rows'][0], head_rows[0]):
            head_rows = head_rows[1:]
        tail['rows'].extend(head_rows)

        if 'page_span' not in tail:
            tail['page_span'] = [curr['page_num'], nxt['page_num']]
        else:
            tail['page_span'].append(nxt['page_num'])

        head['merged_into'] = id(tail)
        merged_ids.add(id(head))

    chunks = []
    for page in all_page_data:
        for t in page['tables']:
            if id(t) in merged_ids:
                continue
            md = table_to_markdown(t['rows'])
            if not md.strip():
                continue
            if 'page_span' in t:
                loc = f"pages {t['page_span'][0]}-{t['page_span'][-1]}"
            else:
                loc = f"page {page['page_num']}"
            chunks.append({
                'text': f"[TABLE on {loc}]\n{md}",
                'page_number': page['page_num'],
                'content_type': 'table',
            })
        chunks.extend(page['text_chunks'])
        chunks.extend(page['image_chunks'])
    return chunks


# Process a PDF file, extracting text, tables, and images, and returning structured data.
def process_pdf(source):

    all_page_data = []

    with pdfplumber.open(source.file.path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            entry = {
                'page_num': page_num,
                'page_height': page.height,
                'tables': [],
                'text_chunks': [],
                'image_chunks': [],
            }

            #Found tables
            found_tables = page.find_tables()
            table_bboxes = []
            for ft in found_tables:
                rows = ft.extract()
                if rows:
                    entry['tables'].append({
                        'rows': rows,
                        'bbox': ft.bbox,
                    })
                    table_bboxes.append(ft.bbox)

            #Found text (removing the table areas)
            if table_bboxes:
                filtered = page.filter(
                    lambda obj: not any(
                        obj['x0'] >= bbox[0] and obj['x1'] <= bbox[2] and
                        obj['top'] >= bbox[1] and obj['bottom'] <= bbox[3] 
                        for bbox in table_bboxes
                    )
                )

                text = filtered.extract_text() or ''
            else:
                text = page.extract_text() or ''
            
            #Chunk the text into smaller pieces to avoid overwhelming the model
            for piece in chunk_words(text):
                entry['text_chunks'].append({
                    'text': piece,
                    'page_number': page_num,
                    'content_type': 'text',
                })

            #Image describe via llava
            for img_meta in page.images:
                try:
                    image_bytes = img_meta.get('stream', None) 
                    if image_bytes is None:
                        continue
                    if hasattr(image_bytes, 'get_data'):
                        img_bytes = image_bytes.get_data()
                    if img_meta.get('width',0) < 100 or img_meta.get('height',0) < 100:
                        continue
                    desc = describe_image(img_bytes, source.title)
                    entry['image_chunks'].append({
                        'text': f"[IMAGE on page {page_num}]\n{desc}",
                        'page_number': page_num,
                        'content_type': 'image',
                    })    
                except Exception as e:
                    entry['image_chunks'].append({
                        'text': f"[IMAGE on page {page_num}]\n[Error describing image: {str(e)}]",
                        'page_number': page_num,
                        'content_type': 'image',
                    })
            all_page_data.append(entry)

        return stitch_cross_page_tables(all_page_data)                 


#DOCX processing 
def process_docx(source):
    doc = Document(source.file.path)
    chunks = []

    for element in doc.element.body:
        
        tag = element.tag.split('}')[-1]
        if tag == 'p':
            text = ''.join(n.text or '' for n in element.iter(qn('w:t')))
            if text.strip():
                chunks.append({
                    'text': text,
                    'page_number': None,
                    'content_type': 'text',
                })

        elif tag == 'tbl':
            rows = []
            for row_el in element.findall('.//' + qn('w:tr')):
                row = []
                for cell_el in row_el.findall('.//' + qn('w:tc')):
                    cell_text = ''.join(n.text or '' for n in cell_el.iter(qn('w:t')))
                    row.append(cell_text.strip())
                rows.append(row)
            if rows:
                md = table_to_markdown(rows)
                chunks.append({
                    'text': f"[TABLE]\n{md}",
                    'page_number': None,
                    'content_type': 'table',
                })
        
    #Inline images
    for rel in doc.part.rels.values():
            if 'image' in rel.reltype:
                try:
                    image_bytes = rel.target_part.blob
                    img = Image.open(io.BytesIO(image_bytes))
                    if img.width < 100 or img.height < 100:
                        continue
                    buf = io.BytesIO()
                    img.save(buf, format='PNG')
                    desc = describe_image(buf.getvalue(), source.title)
                    chunks.append({
                        'text': f"[IMAGE]\n{desc}",
                        'page_number': None,
                        'content_type': 'image',
                    })
                except Exception as e:
                    chunks.append({
                        'text': f"[IMAGE]\n[Error describing image: {str(e)}]",
                        'page_number': None,
                        'content_type': 'image',
                    })
                    
    return chunks                

