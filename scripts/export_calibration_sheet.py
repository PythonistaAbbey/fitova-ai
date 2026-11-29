"""Export the printable ChArUco calibration sheet as PNG (and PDF if img2pdf is installed)."""
import sys

import cv2

from fitova_engine.calibration.charuco import BOARD_VERSION, render_sheet

out = sys.argv[1] if len(sys.argv) > 1 else f"{BOARD_VERSION}.png"
img = render_sheet(dpi=300)
cv2.imwrite(out, img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
try:
    import img2pdf  # optional

    with open(out.rsplit(".", 1)[0] + ".pdf", "wb") as f:
        f.write(img2pdf.convert(out, layout_fun=img2pdf.get_layout_fun((img2pdf.mm_to_pt(210), img2pdf.mm_to_pt(297)))))
except ImportError:
    pass
print("wrote", out)
