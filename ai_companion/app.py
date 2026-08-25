import os
import base64
from io import BytesIO

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    stream_with_context,
    send_file
)

from openai import OpenAI
from dotenv import load_dotenv

from PyPDF2 import PdfReader

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet

from docx import Document


# =========================================================
# CONFIGURATION
# =========================================================

load_dotenv()

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# =========================================================
# PDF UPLOAD
# =========================================================

@app.route(
    "/upload-pdf",
    methods=["POST"]
)
def upload_pdf():

    if "file" not in request.files:

        return jsonify({
            "error": "No PDF file selected."
        }), 400


    file = request.files["file"]


    if file.filename == "":

        return jsonify({
            "error": "Invalid file."
        }), 400


    if not file.filename.lower().endswith(".pdf"):

        return jsonify({
            "error": "Only PDF files are allowed."
        }), 400


    try:

        pdf_reader = PdfReader(
            file
        )

        extracted_text = ""


        for page in pdf_reader.pages:

            page_text = page.extract_text()

            if page_text:

                extracted_text += (
                    page_text +
                    "\n"
                )


        if not extracted_text.strip():

            return jsonify({
                "error":
                "Could not extract text from this PDF."
            }), 400


        # Limit PDF text
        # to avoid extremely large prompts

        extracted_text = (
            extracted_text[:50000]
        )


        return jsonify({

            "success": True,

            "filename":
            file.filename,

            "text":
            extracted_text

        })


    except Exception as e:

        return jsonify({

            "error":
            str(e)

        }), 500


# =========================================================
# IMAGE UPLOAD
# =========================================================

@app.route(
    "/analyze-image",
    methods=["POST"]
)
def analyze_image():

    if "image" not in request.files:

        return jsonify({

            "error":
            "No image selected."

        }), 400


    image = request.files["image"]


    if image.filename == "":

        return jsonify({

            "error":
            "Invalid image."

        }), 400


    allowed_extensions = [

        ".png",
        ".jpg",
        ".jpeg",
        ".webp"

    ]


    extension = os.path.splitext(
        image.filename
    )[1].lower()


    if extension not in allowed_extensions:

        return jsonify({

            "error":
            "Unsupported image format."

        }), 400


    try:

        image_bytes = image.read()


        base64_image = base64.b64encode(
            image_bytes
        ).decode("utf-8")


        if extension == ".png":

            mime_type = "image/png"

        elif extension in [
            ".jpg",
            ".jpeg"
        ]:

            mime_type = "image/jpeg"

        else:

            mime_type = "image/webp"


        data_url = (
            f"data:{mime_type};base64,"
            f"{base64_image}"
        )


        response = client.chat.completions.create(

            model="gpt-4o-mini",

            messages=[

                {

                    "role": "user",

                    "content": [

                        {

                            "type":
                            "text",

                            "text":
                            "Analyze this image in detail. "
                            "Describe what you see and answer "
                            "any important questions about it."

                        },

                        {

                            "type":
                            "image_url",

                            "image_url": {

                                "url":
                                data_url

                            }

                        }

                    ]

                }

            ]

        )


        result = (
            response.choices[0]
            .message.content
        )


        return jsonify({

            "success":
            True,

            "response":
            result

        })


    except Exception as e:

        return jsonify({

            "error":
            str(e)

        }), 500


# =========================================================
# STREAMING CHAT
# =========================================================

@app.route(
    "/chat",
    methods=["POST"]
)
def chat():

    data = request.get_json()

    messages = data.get(
        "messages",
        []
    )


    if not messages:

        return jsonify({

            "error":
            "No messages received."

        }), 400


    def generate():

        try:

            stream = client.chat.completions.create(

                model="gpt-4o-mini",

                messages=messages,

                stream=True

            )


            for chunk in stream:

                if not chunk.choices:

                    continue


                content = (
                    chunk
                    .choices[0]
                    .delta
                    .content
                )


                if content:

                    yield content


        except Exception as e:

            yield (
                "\n\n❌ Error: "
                + str(e)
            )


    return Response(

        stream_with_context(
            generate()
        ),

        content_type=
        "text/plain; charset=utf-8"

    )


# =========================================================
# EXPORT PDF
# =========================================================

@app.route(
    "/export-pdf",
    methods=["POST"]
)
def export_pdf():

    data = request.get_json()

    messages = data.get(
        "messages",
        []
    )


    buffer = BytesIO()


    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=40,

        leftMargin=40,

        topMargin=40,

        bottomMargin=40

    )


    styles = getSampleStyleSheet()

    story = []


    story.append(

        Paragraph(

            "AI Companion Chat",

            styles["Title"]

        )

    )


    story.append(
        Spacer(
            1,
            20
        )
    )


    for message in messages:

        role = message.get(
            "role",
            ""
        )

        content = message.get(
            "content",
            ""
        )


        if role == "user":

            title = "User"

        else:

            title = "AI Companion"


        story.append(

            Paragraph(

                f"<b>{title}</b>",

                styles["Heading3"]

            )

        )


        # Escape basic HTML

        content = (
            content
            .replace(
                "&",
                "&amp;"
            )
            .replace(
                "<",
                "&lt;"
            )
            .replace(
                ">",
                "&gt;"
            )
        )


        content = content.replace(
            "\n",
            "<br/>"
        )


        story.append(

            Paragraph(

                content,

                styles["BodyText"]

            )

        )


        story.append(

            Spacer(
                1,
                15
            )

        )


    document.build(
        story
    )


    buffer.seek(0)


    return send_file(

        buffer,

        as_attachment=True,

        download_name=
        "AI_Companion_Chat.pdf",

        mimetype=
        "application/pdf"

    )


# =========================================================
# EXPORT DOCX
# =========================================================

@app.route(
    "/export-docx",
    methods=["POST"]
)
def export_docx():

    data = request.get_json()

    messages = data.get(
        "messages",
        []
    )


    document = Document()


    document.add_heading(

        "AI Companion Chat",

        level=1

    )


    for message in messages:

        role = message.get(
            "role",
            ""
        )

        content = message.get(
            "content",
            ""
        )


        if role == "user":

            title = "User"

        else:

            title = "AI Companion"


        document.add_heading(

            title,

            level=2

        )


        document.add_paragraph(
            content
        )


    buffer = BytesIO()


    document.save(
        buffer
    )


    buffer.seek(0)


    return send_file(

        buffer,

        as_attachment=True,

        download_name=
        "AI_Companion_Chat.docx",

        mimetype=
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    )


# =========================================================
# RUN APP
# =========================================================

if __name__ == "__main__":

    app.run(

        debug=True,

        host="0.0.0.0",

        port=5000

    )