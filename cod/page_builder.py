import re
from cod.models import ReaderPage


_LIST_ITEM_RE = re.compile(r"^(?:[-*•▪◦‣–—]|\d+[.)])\s+")
_SENTENCE_END_RE = re.compile(r'[.!?…]["”\')\]]*$')


class PageBuilder:

    def __init__(self, max_chars=2200):
        self.max_chars = max_chars

    def reflow_paragraphs(self, text: str) -> list[str]:
        """
        Merge hard-wrapped PDF lines into clean paragraphs while keeping
        intentional paragraph and list breaks.
        """
        if not text:
            return []

        # Normalize line endings and collapse runs of spaces/tabs inside lines.
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

        paragraphs: list[str] = []
        current_lines: list[str] = []

        def flush_current() -> None:
            if not current_lines:
                return
            merged = " ".join(part.strip() for part in current_lines if part.strip())
            merged = re.sub(r"[ \t]+", " ", merged).strip()
            if merged:
                paragraphs.append(merged)
            current_lines.clear()

        for raw_line in lines:
            stripped = raw_line.strip()

            # Blank line always ends the current paragraph.
            if not stripped:
                flush_current()
                continue

            leading_spaces = len(raw_line) - len(raw_line.lstrip(" "))
            is_list_item = bool(_LIST_ITEM_RE.match(stripped))

            starts_new_block = False
            if current_lines:
                prev_stripped = current_lines[-1].strip()

                # Indented line or list item starts a new paragraph/item.
                if leading_spaces >= 4 or is_list_item:
                    starts_new_block = True
                # If previous line ended a sentence and current starts with a capital/quote,
                # check if the current line looks like a short standalone heading/label.
                elif (
                    _SENTENCE_END_RE.search(prev_stripped)
                    and len(stripped) <= 65
                    and not stripped.endswith((".", ",", ";", ":"))
                    and stripped[0].isupper()
                ):
                    starts_new_block = True

            if starts_new_block:
                flush_current()

            current_lines.append(stripped)

        flush_current()
        return paragraphs

    def split_text(self, text):
        """
        Reflow extracted text into paragraphs, then group them into chunks
        up to `self.max_chars` without splitting inside a paragraph when possible.
        """
        paragraphs = self.reflow_paragraphs(text)

        chunks = []
        current = ""

        for paragraph in paragraphs:
            while len(paragraph) > self.max_chars:
                if current:
                    chunks.append(current)
                    current = ""

                split_at = paragraph.rfind(" ", 0, self.max_chars)
                if split_at <= 0:
                    split_at = self.max_chars

                chunks.append(paragraph[:split_at].strip())
                paragraph = paragraph[split_at:].strip()

            candidate = (
                f"{current}\n\n{paragraph}"
                if current else paragraph
            )

            if len(candidate) > self.max_chars:
                if current:
                    chunks.append(current)
                current = paragraph
            else:
                current = candidate

        if current:
            chunks.append(current)

        return chunks

    def build_text_pages(self, text, source_page):
        pages = []

        for chunk in self.split_text(text):
            pages.append(
                ReaderPage(
                    index=0,
                    page_type="text",
                    source_pdf_page=source_page,
                    text=chunk
                )
            )

        return pages

    def build_image_page(
        self,
        image_data,
        image_format,
        source_page
    ):
        return ReaderPage(
            index=0,
            page_type="image",
            source_pdf_page=source_page,
            image_data=image_data,
            image_format=image_format
        )