"""Draw printable pages of every marker in config/markers.yaml.

    python3 tools/make_markers.py [out_dir]        # default: markers/ in the current folder

Writes two A4 PDFs: markers_guide.pdf (where each marker goes) and markers.pdf (the markers to cut
out), plus a 300 dpi PNG of each marker page. Print markers.pdf at 100 % ("actual size", no "fit to page"), then
measure the 100 mm ruler at the bottom of each page: if it is not 100 mm, the printer scaled the
page and the markers are the wrong size. Cut along the grey lines, keeping the white margin.
"""
import os
import zlib
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ros2_ws', 'src', 'unbeatabot'))
from unbeatabot.markers import Layout, marker_image  # noqa: E402

DPI = 300
PAGE_MM = (210, 297)
EDGE_MM = 12            # page margin, inside what most printers can reach
LABEL_MM = 6            # room under each marker for its label


def px(mm):
    return int(round(mm * DPI / 25.4))


def pieces(layout):
    """[(id, size_mm, label)] for every marker, in printing order."""
    sizes = layout.print_mm
    out = [(i, sizes['corner'], f'ID {i}: corner by sq {s}') for i, s in zip(layout.corner_ids, (1, 3, 9, 7))]
    out += [(i, sizes['square'], f'ID {i}: square {s}') for s, i in enumerate(layout.square_ids, start=1)]
    out += [(i, sizes['x_token'], f'{i}: X') for i in layout.x_ids]
    out += [(i, sizes['o_token'], f'ID {i}: O piece') for i in layout.o_ids]
    return out


def pages(layout):
    width, height = px(PAGE_MM[0]), px(PAGE_MM[1])
    sheet = None
    out = []
    x = y = row_height = 0

    def new_page():
        page = np.full((height, width), 255, np.uint8)
        ruler_y = height - px(EDGE_MM)
        left = px(EDGE_MM)
        cv2.line(page, (left, ruler_y), (left + px(100), ruler_y), 0, 3)
        for k in range(11):
            tick = px(3 if k % 5 else 6)
            cv2.line(page, (left + px(10 * k), ruler_y), (left + px(10 * k), ruler_y - tick), 0, 3)
        cv2.putText(page, '100 mm: check with a ruler', (left + px(105), ruler_y), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 2)
        return page

    for marker_id, size, label in pieces(layout):
        margin = size / 6                       # one marker cell of white all round
        cell_w, cell_h = px(size + 2 * margin), px(size + 2 * margin + LABEL_MM)
        if sheet is None:
            sheet, x, y, row_height = new_page(), px(EDGE_MM), px(EDGE_MM), 0
        if x + cell_w > width - px(EDGE_MM):
            x, y, row_height = px(EDGE_MM), y + row_height, 0
        if y + cell_h > height - px(EDGE_MM + 15):
            out.append(sheet)
            sheet, x, y, row_height = new_page(), px(EDGE_MM), px(EDGE_MM), 0
        m = px(margin)
        sheet[y + m:y + m + px(size), x + m:x + m + px(size)] = marker_image(marker_id, px(size), layout.dictionary)
        cv2.rectangle(sheet, (x, y), (x + cell_w, y + cell_h), 190, 1)
        cv2.putText(sheet, label, (x + m, y + px(size + margin + LABEL_MM * 0.7)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, 0, 2)
        x += cell_w
        row_height = max(row_height, cell_h)
    out.append(sheet)
    return out


def _text(page, text, x, y, scale=1.3, bold=2):
    cv2.putText(page, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, 0, bold, cv2.LINE_AA)


def _centred(page, text, cx, y, scale=1.0, bold=2):
    """Text centred on cx, kept inside the page margins."""
    w = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, bold)[0][0]
    x = min(max(cx - w // 2, px(EDGE_MM)), page.shape[1] - px(EDGE_MM) - w)
    _text(page, text, x, y, scale, bold)


def _thumb(page, marker_id, cx, cy, side, layout):
    """A small picture of a marker centred at (cx, cy), with a white margin, for the guide only."""
    pad = side // 6
    page[cy - side // 2 - pad:cy + side // 2 + pad, cx - side // 2 - pad:cx + side // 2 + pad] = 255
    page[cy - side // 2:cy - side // 2 + side, cx - side // 2:cx - side // 2 + side] = marker_image(
        marker_id, side, layout.dictionary)


def guide_page(layout):
    """Page 1: where each marker goes, with small pictures to match them by eye. Not for cutting out."""
    width, height = px(PAGE_MM[0]), px(PAGE_MM[1])
    page = np.full((height, width), 255, np.uint8)
    left = px(EDGE_MM)
    _text(page, 'Unbeatabot markers: where each one goes', left, px(22), 2.2, 4)
    _text(page, 'This is the guide. Cut the markers out of the markers PDF, not this page.', left, px(31), 1.2)

    # The board, as seen from above with square 1 at the top left.
    cell, top = px(30), px(60)
    x0 = (width - 3 * cell) // 2
    for k in range(4):
        cv2.line(page, (x0 + k * cell, top), (x0 + k * cell, top + 3 * cell), 0, 4)
        cv2.line(page, (x0, top + k * cell), (x0 + 3 * cell, top + k * cell), 0, 4)
    for square, marker_id in enumerate(layout.square_ids, start=1):
        row, col = divmod(square - 1, 3)
        cx, cy = x0 + col * cell + cell // 2, top + row * cell + cell // 2
        _thumb(page, marker_id, cx, cy - px(4), px(13), layout)
        _centred(page, f'Square {square}  (ID {marker_id})', cx, cy + px(13), 1.0)
    off = px(layout.corner_offset * 1000 * 30 / (layout.square_size * 1000))     # at the drawing's scale
    corners = [(x0 - off, top - off), (x0 + 3 * cell + off, top - off),
               (x0 + 3 * cell + off, top + 3 * cell + off), (x0 - off, top + 3 * cell + off)]
    for marker_id, square, (cx, cy) in zip(layout.corner_ids, (1, 3, 9, 7), corners):
        _thumb(page, marker_id, cx, cy, px(9), layout)
        below = cy + px(11) if square in (7, 9) else cy - px(8)
        _centred(page, f'ID {marker_id}: corner by square {square}', cx, below, 1.0)

    y = top + 3 * cell + off + px(24)
    mm, off_mm = layout.print_mm, round(layout.corner_offset * 1000)
    xs, os_ = f'{layout.x_ids[0]}-{layout.x_ids[-1]}', f'{layout.o_ids[0]}-{layout.o_ids[-1]}'
    lines = [
        ('BOARD', True),
        (f'- Squares (IDs 10-18, {mm["square"]} mm): one in the middle of each square, as close as you can.', False),
        ('  Calibration takes them as the square centres and tells you if one is off.', False),
        (f'- Corners (IDs 0-3, {mm["corner"]} mm): just outside each grid corner, about {off_mm} mm out.', False),
        ('  Exact placement doesn\'t matter: calibration reads where they are. They must move with', False),
        ('  the board, so stick them to card under it, or to the table if the board stays put.', False),
        ('PIECES', True),
        (f'- X (IDs {xs}, {mm["x_token"]} mm): one on the middle square of each plus.', False),
        ('  Line the marker\'s edges up with the plus\'s arms.', False),
        (f'- O (IDs {os_}, {mm["o_token"]} mm): one in the centre of each disc, any way round.',
         False),
        ('  Every piece needs its own ID: never use the same marker twice.', False),
        ('PRINTING', True),
        ('- Print at 100 % / "Actual size" (not "Fit to page"), on matte paper if you can.', False),
        ('- Check the 100 mm ruler at the bottom of each page with a real ruler.', False),
        ('- Cut along the grey lines, keeping the white border round each marker. Glue it flat.', False),
    ]
    for text, heading in lines:
        y += px(3) if heading else 0
        _text(page, text, left, y, 1.35 if heading else 1.1, 3 if heading else 2)
        y += px(6.5)
    return page


def write_pdf(path, images):
    """A PDF with one grey image filling each A4 page, so it prints at its real size."""
    w_pt, h_pt = PAGE_MM[0] * 72 / 25.4, PAGE_MM[1] * 72 / 25.4
    objects = []

    def add(body):
        objects.append(body)
        return len(objects)

    pages_id = add(None)
    kids = []
    for image in images:
        h, w = image.shape
        data = zlib.compress(image.tobytes(), 9)
        img = add(b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray '
                  b'/BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n' % (w, h, len(data))
                  + data + b'\nendstream')
        draw = b'q %.2f 0 0 %.2f 0 0 cm /Im Do Q' % (w_pt, h_pt)
        content = add(b'<< /Length %d >>\nstream\n' % len(draw) + draw + b'\nendstream')
        kids.append(add(b'<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Contents %d 0 R '
                        b'/Resources << /XObject << /Im %d 0 R >> >> >>' % (pages_id, w_pt, h_pt, content, img)))
    objects[pages_id - 1] = b'<< /Type /Pages /Kids [%s] /Count %d >>' % (
        b' '.join(b'%d 0 R' % k for k in kids), len(kids))
    catalog = add(b'<< /Type /Catalog /Pages %d 0 R >>' % pages_id)
    out = bytearray(b'%PDF-1.4\n')
    offsets = []
    for n, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % n + body + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
    out += b''.join(b'%010d 00000 n \n' % o for o in offsets)
    out += b'trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, catalog, xref)
    with open(path, 'wb') as f:
        f.write(out)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else 'markers'
    os.makedirs(out_dir, exist_ok=True)
    layout = Layout.load()
    guide, sheets = guide_page(layout), pages(layout)
    for n, page in enumerate(sheets, start=1):
        cv2.imwrite(os.path.join(out_dir, f'markers_page{n}.png'), page, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    write_pdf(os.path.join(out_dir, 'markers_guide.pdf'), [guide])
    write_pdf(os.path.join(out_dir, 'markers.pdf'), sheets)
    print(os.path.join(out_dir, 'markers_guide.pdf'), '(where each marker goes)')
    print(os.path.join(out_dir, 'markers.pdf'), '(print at 100 % and cut out)')


if __name__ == '__main__':
    main()
