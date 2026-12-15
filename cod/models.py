
from dataclasses import dataclass
from typing import Optional


@dataclass
class ReaderPage:
    index: int
    page_type: str
    source_pdf_page: int

    text: Optional[str] = None
    image_data: Optional[str] = None
    image_format: Optional[str] = None

    def to_dict(self):
        return {
            "index": self.index,
            "type": self.page_type,
            "source_pdf_page": self.source_pdf_page,
            "text": self.text,
            "image_data": self.image_data,
            "image_format": self.image_format
        }
