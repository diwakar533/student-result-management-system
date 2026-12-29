"""Generate a downloadable academic report from an authorized record."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from core import DetailedStudentReport


def generate_pdf(record):
    output = BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(output, pagesize=A4, title="AcadTrack Student Result",
                            author="AcadTrack", rightMargin=48, leftMargin=48)
    rows = [[Paragraph(escape(str(k)), styles["BodyText"]),
             Paragraph(escape(str(v)), styles["BodyText"])]
            for k, v in DetailedStudentReport().generate_report(record).items()]
    table = Table(rows, colWidths=[170, 310])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#E8EFF9")),
        ("ROWBACKGROUNDS", (1,0), (1,-1), [colors.white, colors.HexColor("#F6F8FB")]),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
        ("TOPPADDING", (0,0), (-1,-1), 10),
        ("LINEBELOW", (0,0), (-1,-1), .4, colors.HexColor("#D9E5EF")),
    ]))
    doc.build([Paragraph("AcadTrack", styles["Title"]),
               Paragraph("Student academic result", styles["Heading2"]),
               Spacer(1, 14), table])
    return output.getvalue()
