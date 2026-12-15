
from io import BytesIO

from pypdf import PdfReader, PdfWriter


class PDFProgress:

    READER_PAGE_KEY = "/PsssPsssPssReaderPage"
    PDF_PAGE_KEY = "/PsssPsssPssPDFPage"
    VERSION_KEY = "/PsssPsssPssVersion"

    @staticmethod
    def read_progress(pdf_bytes):

        reader = PdfReader(BytesIO(pdf_bytes))

        metadata = reader.metadata or {}

        try:
            reader_page = int(
                metadata.get(
                    PDFProgress.READER_PAGE_KEY,
                    0
                )
            )

            pdf_page = int(
                metadata.get(
                    PDFProgress.PDF_PAGE_KEY,
                    1
                )
            )

            return max(0, reader_page), max(1, pdf_page)

        except (ValueError, TypeError):
            return 0, 1

    @staticmethod
    def save_progress(
        pdf_bytes,
        reader_page,
        source_pdf_page
    ):

        reader = PdfReader(BytesIO(pdf_bytes))

        if reader.is_encrypted:
            raise ValueError(
                "Encrypted PDFs are not supported."
            )

        writer = PdfWriter()

        writer.clone_document_from_reader(reader)

        writer.add_metadata({
            PDFProgress.READER_PAGE_KEY: str(reader_page),
            PDFProgress.PDF_PAGE_KEY: str(source_pdf_page),
            PDFProgress.VERSION_KEY: "1"
        })

        output = BytesIO()

        writer.write(output)

        return output.getvalue()
