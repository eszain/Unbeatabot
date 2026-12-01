import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2 } from '@/components/docs/prose';

export function MarkersDoc() {
  return (
    <>
      <p>
        Every square, board corner, and X/O token carries a printed OpenCV <code>DICT_4X4_50</code> ArUco marker. This
        allows one angled overhead camera to read the board state, measure exact square centers in the arm&apos;s frame,
        and detect off-board spare pieces with orientation.
      </p>

      <DocH2 id="printing">Generating &amp; Printing Markers</DocH2>
      <p>Generate the printable A4 PDFs and placement guide from the repository root:</p>
      <CodeSnippet
        title="Generate A4 PDFs & 300 DPI PNGs"
        code={`python3 tools/make_markers.py markers`}
      />
      <p>
        This produces <code>markers/markers_guide.pdf</code> (layout diagram) and <code>markers/markers.pdf</code>{' '}
        (printable cutouts).
      </p>
      <Callout type="warning" title="Print at 100% / Actual Size">
        Disable &quot;Fit to Page&quot; when printing <code>markers.pdf</code>. Measure the{' '}
        <strong>100 mm ruler</strong> at the bottom of the sheet after printing—if it is not exactly 100 mm, the
        markers will be scaled. Use matte paper, cut along the grey borders (preserving the white quiet zone), and glue
        them flat.
      </Callout>

      <DocH2 id="assignments">DICT_4X4_50 Marker Assignments</DocH2>
      <p>All IDs and dimensions are defined in <code>ros2_ws/src/unbeatabot/config/markers.yaml</code>:</p>
      <table>
        <thead>
          <tr>
            <th>Marker IDs</th>
            <th>Role</th>
            <th>Printed Size</th>
            <th>Placement</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>0, 1, 2, 3</code></td>
            <td>Board corners</td>
            <td><code>30 mm</code></td>
            <td>Outside the grid by squares 1, 3, 9, and 7 (<code>corner_offset: 0.035 m</code>)</td>
          </tr>
          <tr>
            <td><code>10 – 18</code></td>
            <td>Squares 1 to 9</td>
            <td><code>30 mm</code></td>
            <td>Centered inside each square; hidden when a piece covers the square</td>
          </tr>
          <tr>
            <td><code>20 – 29</code></td>
            <td>X tokens</td>
            <td><code>15 mm</code></td>
            <td>On the 21 mm center square of the foam plus, edges aligned with arms</td>
          </tr>
          <tr>
            <td><code>30 – 39</code></td>
            <td>O tokens</td>
            <td><code>30 mm</code></td>
            <td>Centered on top of each 70 mm O disc (<code>o_height ≈ 20.6 mm</code>)</td>
          </tr>
        </tbody>
      </table>

      <DocH2 id="physical-layout">Physical Board &amp; Spare Pieces Layout</DocH2>
      <ul>
        <li>
          Tape the board sheet flat within the arm&apos;s reach (<code>square_size ≈ 11.15 cm</code>; keep Square 7/9
          clear of <code>x &gt; 0.45 m</code>).
        </li>
        <li>
          Stand <strong>4–5 spare O tokens</strong> beside the board on the arm/O side (<code>-y</code>) within reach and
          inside the camera&apos;s field of view.
        </li>
        <li>Keep unused spare markers out of the camera&apos;s view so no stray tokens are detected.</li>
      </ul>

      <DocH2 id="board-reading">Board Reading &amp; Covered (<code>?</code>) Semantics</DocH2>
      <p>
        Any <strong>4 visible corner or square markers</strong> are enough to locate the board homography, so a
        player&apos;s hand momentarily crossing the grid does not lose tracking.
      </p>
      <p>
        A token only counts as placed on a square once that square&apos;s own center marker (<code>10–18</code>) is
        hidden. If a square marker disappears without a clearly decoded token on top (for instance, a hand blocking it or
        a momentary missed X marker), <code>read_board()</code> marks that cell as covered (<code>?</code>) and{' '}
        <code>MarkerWatcher</code> waits until the move stays still and unambiguous.
      </p>

      <DocH2 id="parallax">3D Ray Parallax Correction &amp; <code>/spare_pieces</code></DocH2>
      <p>
        Token markers sit ~21–23 mm above the table on top of the foam pieces. Viewed from an angled tripod camera, a
        table-only homography projects the raised marker several centimetres farther from the camera than where the
        piece actually rests on the table.
      </p>
      <p>
        Once calibrated, <code>Calibration</code> stores the 3D camera lens position (e.g.,{' '}
        <code>[0.73, -0.0651, 0.3119]</code> in <code>marker_calibration.yaml</code>) and intersects the camera ray at
        the token&apos;s height:
      </p>
      <ul>
        <li>
          <code>to_arm(pixel, z)</code> — maps a pixel at height <code>z</code> into the arm&apos;s base frame.
        </li>
        <li>
          <code>drop(pixel, height)</code> — finds the pixel directly beneath a raised marker on the table.
        </li>
        <li>
          <code>to_pixel(x, y, z)</code> — projects an arm-frame 3D point back into camera image coordinates.
        </li>
      </ul>
      <p>
        <code>marker_input</code> publishes all off-board tokens on <code>/spare_pieces</code> as JSON objects{' '}
        <code>&#123;id, shape, x, y, z, angle&#125;</code>, allowing <code>game_manager</code> to pick the nearest
        reachable spare token with <code>arm.pick_at</code> instead of relying only on fixed tray coordinates. Synthetic
        tests achieve ~0.1 mm square center error and ~0.8 mm / 2.5° token pose accuracy.
      </p>
    </>
  );
}
