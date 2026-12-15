from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Preformatted,
)


def _plain_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def _add_text(story, value, style):
    text = _plain_text(value).strip()
    if not text:
        return

    escaped = escape(text).replace("\n", "<br/>")
    story.append(Paragraph(escaped, style))
    story.append(Spacer(1, 3 * mm))


def _add_sources(story, sources, heading_style, body_style):
    if not sources:
        return

    story.append(Paragraph("Sources", heading_style))

    if isinstance(sources, (str, dict)):
        sources = [sources]

    for index, source in enumerate(sources, 1):
        story.append(Paragraph(f"Source {index}", heading_style))
        _add_text(story, source, body_style)


def build_conversation_pdf(conversation, title="Conversation Export"):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=title,
        author="PyTorch Knowledge Studio",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "StudioTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=19,
        leading=24,
        spaceAfter=8 * mm,
    )

    heading_style = ParagraphStyle(
        "MessageHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        spaceBefore=4 * mm,
        spaceAfter=3 * mm,
    )

    body_style = ParagraphStyle(
        "StudioBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#292633"),
        splitLongWords=True,
    )

    code_style = ParagraphStyle(
        "StudioCode",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=7.5,
        leading=10,
        backColor=colors.HexColor("#F0EDF5"),
    )

    story = [
        Paragraph(escape(title), title_style),
        Paragraph(
            f"Exported: {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
            body_style,
        ),
        Spacer(1, 5 * mm),
    ]

    messages = conversation.get("messages", [])

    if not messages:
        _add_text(story, "No messages in this conversation.", body_style)

    for index, message in enumerate(messages, 1):
        role = message.get("role", "assistant")
        label = "You" if role == "user" else "Assistant"

        story.append(
            Paragraph(f"{index}. {label}", heading_style)
        )

        content = message.get("content", "")
        _add_text(story, content, body_style)

        attachments = message.get("attachments", [])
        if attachments:
            _add_text(
                story,
                "Attachments: " + ", ".join(map(str, attachments)),
                body_style,
            )

        if role != "user":
            _add_sources(
                story,
                message.get("sources", []),
                heading_style,
                body_style,
            )

            for key in ("status", "assessment_explanation"):
                if message.get(key):
                    _add_text(
                        story,
                        f"{key.replace('_', ' ').title()}: "
                        f"{message[key]}",
                        body_style,
                    )

    doc.build(story)
    return buffer.getvalue()