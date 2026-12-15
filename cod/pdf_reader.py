import base64
import mimetypes
from io import BytesIO

from js import console, document
from pyscript import display
from pypdf import PdfReader

from cod.page_builder import PageBuilder

HTML_CONSOLE_ID = "html-console"


def log_html(message: str, level: str = "INFO") -> None:
    """Write a log line to the HTML console element (if present) and browser console."""
    line = f"[{level}] {message}"

    try:
        console.log(line)
    except Exception:
        pass

    try:
        target_el = document.getElementById(HTML_CONSOLE_ID)
        if target_el is not None:
            display(line, target=HTML_CONSOLE_ID, append=True)
            target_el.scrollTop = target_el.scrollHeight
    except Exception:
        pass


class PDFReader:

    def __init__(self, max_chars=2200, log_callback=log_html):
        self.page_builder = PageBuilder(max_chars)
        self.log = log_callback or (lambda msg, level="INFO": None)

    def _unlock_pdf(self, reader: PdfReader, password: str | None = None) -> PdfReader:
        if not reader.is_encrypted:
            return reader

        candidates = [password] if password is not None else ["", " "]
        for pwd in candidates:
            label = "<empty>" if pwd == "" else repr(pwd)
            try:
                status = reader.decrypt(pwd)
                if status:
                    return reader
            except Exception as exc:
                self.log(f"decrypt({label}) raised {type(exc).__name__}: {exc}", level="WARN")

        raise ValueError(
            "PDF is encrypted and could not be unlocked with a blank password. "
            "(If it uses AES encryption, ensure 'pycryptodome' is in pyscript.toml.)"
        )

    def read(self, pdf_bytes, password=None):
        self.log(f"Starting PDF parse ({len(pdf_bytes)} bytes).")

        reader = PdfReader(BytesIO(pdf_bytes))
        reader = self._unlock_pdf(reader, password=password)

        total_pdf_pages = len(reader.pages)
        reader_pages = []

        for pdf_index, pdf_page in enumerate(reader.pages):
            page_number = pdf_index + 1

            # Extract text.
            try:
                text = pdf_page.extract_text() or ""
            except Exception as exc:
                self.log(
                    f"Page {page_number}: text extraction error ({exc})",
                    level="WARN",
                )
                text = ""

            text_pages = self.page_builder.build_text_pages(text, page_number)
            reader_pages.extend(text_pages)

            # Extract images.
            try:
                images = list(pdf_page.images)
            except Exception as exc:
                self.log(
                    f"Page {page_number}: could not list images ({exc})",
                    level="WARN",
                )
                images = []

            for image in images:
                try:
                    image_bytes = image.data
                    if not image_bytes:
                        continue

                    image_name = image.name or "image.png"
                    mime_type, _ = mimetypes.guess_type(image_name)
                    if not mime_type:
                        mime_type = "image/png"

                    encoded = base64.b64encode(image_bytes).decode("ascii")
                    image_data = f"data:{mime_type};base64,{encoded}"
                    image_format = image_name.rsplit(".", 1)[-1].lower()

                    image_page = self.page_builder.build_image_page(
                        image_data,
                        image_format,
                        page_number,
                    )
                    reader_pages.append(image_page)
                except Exception as exc:
                    self.log(
                        f"Page {page_number}: skipped image ({exc})",
                        level="WARN",
                    )
                    continue

        for index, page in enumerate(reader_pages):
            page.index = index

        self.log(f"Finished parsing {total_pdf_pages} PDF page(s) into {len(reader_pages)} section(s).")
        return reader_pages