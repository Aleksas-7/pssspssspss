import asyncio
import json
from sys import path as path
from urllib.parse import quote

if "/cod" not in path:
    path.insert(0, "/cod")

from js import Uint8Array, clearInterval, clearTimeout, document, fetch, navigator, setInterval, setTimeout, window
from pyodide.ffi import create_proxy
from pyscript import when

from cod.pdf_reader import PDFReader


ORIG_LANG_STORAGE_KEY = "pssspssspss_orig_lang"
TGT_LANG_STORAGE_KEY = "pssspssspss_tgt_lang"
EMAIL_STORAGE_KEY = "pssspssspss_mymemory_email"
POS_PREFIX = "pssspssspss_pos::"


class ReaderApp:

    def __init__(self):
        self.pdf_bytes = None
        self.reader_pages = []
        self.page_elements = []

        self.original_language = "auto"
        self.target_language = "en"
        self.mymemory_email = ""
        self.text_size = 20
        self.file_name = "document.pdf"

        self.selection_timer = None
        self.pending_selection_text = ""
        self.dismissed_for_selection = ""
        self.save_interval_id = None
        self._save_interval_proxy = None

        self.reader = PDFReader(max_chars=2200)

        self.upload_screen = document.getElementById("upload-screen")
        self.reader_screen = document.getElementById("reader-screen")
        self.reader_container = document.querySelector(".reader-container")
        self.page_content = document.getElementById("page-content")
        self.page_type = document.getElementById("page-type")
        self.upload_status = document.getElementById("upload-status")
        self.saved_docs_section = document.getElementById("saved-docs-section")
        self.saved_docs_list = document.getElementById("saved-docs-list")
        self.email_input = document.getElementById("mymemory-email")

        self.translation_popup = document.getElementById("translation-popup")
        self.translate_btn = document.getElementById("translate-popup-btn")
        self.translation_text = document.getElementById("translation-text")
        self.copy_btn = document.getElementById("copy-translation-btn")
        self.close_btn = document.getElementById("close-translation-btn")

        self.restore_languages()
        self.restore_email()
        self.enable_upload()
        self.render_saved_documents()

    def enable_upload(self):
        pdf_input = document.getElementById("pdf-upload")
        upload_box = document.getElementById("upload-box")
        title = document.getElementById("upload-label-title")
        sub = document.getElementById("upload-label-sub")
        icon = upload_box.querySelector(".upload-icon")

        pdf_input.disabled = False
        upload_box.classList.remove("disabled")
        upload_box.setAttribute("aria-disabled", "false")
        if icon:
            icon.textContent = "↑"
        if title:
            title.textContent = "Choose a PDF"
        if sub:
            sub.textContent = "Select a document from your device"

    # --------------------------------------------------
    # SAVED DOCUMENTS QUICK-LIST
    # --------------------------------------------------

    def get_saved_documents(self):
        items = []
        storage = window.localStorage
        for i in range(storage.length):
            key = storage.key(i)
            if key and key.startswith(POS_PREFIX):
                doc_name = key[len(POS_PREFIX):]
                snippet = storage.getItem(key) or ""
                if doc_name and snippet:
                    items.append((doc_name, snippet))
        items.sort(key=lambda pair: pair[0].lower())
        return items

    def render_saved_documents(self):
        if not self.saved_docs_section or not self.saved_docs_list:
            return

        docs = self.get_saved_documents()
        self.saved_docs_list.innerHTML = ""

        if not docs:
            self.saved_docs_section.hidden = True
            return

        self.saved_docs_section.hidden = False

        for doc_name, snippet in docs:
            card = document.createElement("div")
            card.style.cssText = (
                "background: #f4f2ed; border-radius: 8px; padding: 10px 12px; "
                "display: flex; flex-direction: column; gap: 4px;"
            )

            header = document.createElement("div")
            header.style.cssText = "display: flex; justify-content: space-between; align-items: center; gap: 8px;"

            title_el = document.createElement("strong")
            title_el.style.cssText = "font-size: 13px; word-break: break-word;"
            title_el.textContent = doc_name

            hint_el = document.createElement("span")
            hint_el.style.cssText = "font-size: 11px; opacity: 0.65; white-space: nowrap;"
            hint_el.textContent = "Pick file to resume"

            snippet_el = document.createElement("div")
            snippet_el.style.cssText = (
                "font-size: 12px; opacity: 0.8; white-space: nowrap; "
                "overflow: hidden; text-overflow: ellipsis;"
            )
            snippet_el.textContent = snippet

            def make_click_handler(target_name):
                def on_click(event):
                    self.upload_status.textContent = f'Select "{target_name}" above to resume from its saved position.'
                    pdf_input = document.getElementById("pdf-upload")
                    if pdf_input and not pdf_input.disabled:
                        pdf_input.click()
                return create_proxy(on_click)

            card.addEventListener("click", make_click_handler(doc_name))
            card.style.cursor = "pointer"

            header.appendChild(title_el)
            header.appendChild(hint_el)
            card.appendChild(header)
            card.appendChild(snippet_el)
            self.saved_docs_list.appendChild(card)

    # --------------------------------------------------
    # LOCALSTORAGE POSITION (SAVED EVERY FEW SECONDS)
    # --------------------------------------------------

    def _storage_key(self):
        return f"{POS_PREFIX}{self.file_name}"

    def _get_visible_block_index(self):
        if not self.page_elements or not self.reader_container:
            return 0

        container_top = self.reader_container.getBoundingClientRect().top

        best_idx = 0
        for idx, el in enumerate(self.page_elements):
            rect = el.getBoundingClientRect()
            if rect.top <= container_top + 120:
                best_idx = idx
            else:
                break

        return best_idx

    def save_reading_position(self):
        if self.reader_screen.hidden or not self.reader_pages or not self.file_name:
            return

        anchor_idx = self._get_visible_block_index()

        snippet = ""
        for idx in range(anchor_idx, -1, -1):
            page = self.reader_pages[idx]
            if page.page_type == "text" and page.text:
                snippet = page.text.strip()[:100]
                break

        if snippet:
            window.localStorage.setItem(self._storage_key(), snippet)

    def start_auto_save(self):
        self.stop_auto_save()

        def tick():
            self.save_reading_position()

        self._save_interval_proxy = create_proxy(tick)
        self.save_interval_id = setInterval(self._save_interval_proxy, 3000)

    def stop_auto_save(self):
        if self.save_interval_id is not None:
            clearInterval(self.save_interval_id)
            self.save_interval_id = None
        self._save_interval_proxy = None

    def restore_scroll_position(self):
        saved_snippet = window.localStorage.getItem(self._storage_key())
        if not saved_snippet:
            if self.reader_container:
                self.reader_container.scrollTop = 0
            return

        for idx, page in enumerate(self.reader_pages):
            if page.page_type == "text" and page.text and saved_snippet in page.text:
                if idx < len(self.page_elements):
                    self.page_elements[idx].scrollIntoView()
                    return

        if self.reader_container:
            self.reader_container.scrollTop = 0

    # --------------------------------------------------
    # UPLOAD & RENDER SCROLLABLE DOCUMENT
    # --------------------------------------------------

    async def upload(self, file):
        if file is None:
            return

        self.upload_status.textContent = "Reading PDF..."

        try:
            self.file_name = file.name
            array_buffer = await file.arrayBuffer()
            self.pdf_bytes = bytes(Uint8Array.new(array_buffer).to_py())

            self.upload_status.textContent = "Extracting text and images..."
            self.reader_pages = self.reader.read(self.pdf_bytes)

            if not self.reader_pages:
                self.upload_status.textContent = "No readable text or images were found."
                return

            self.render_all_pages()

            self.upload_screen.hidden = True
            self.reader_screen.hidden = False
            self.update_text_size()
            self.hide_translation()

            def after_show():
                self.restore_scroll_position()
                self.start_auto_save()

            setTimeout(create_proxy(after_show), 50)

        except Exception as error:
            self.upload_status.textContent = f"Could not read PDF: {error}"
            print(error)

    def render_all_pages(self):
        self.page_content.innerHTML = ""
        self.page_elements = []

        for page in self.reader_pages:
            block = document.createElement("div")
            block.style.marginBottom = "28px"

            if page.page_type == "text":
                text_element = document.createElement("div")
                text_element.className = "text-page"
                text_element.textContent = page.text or ""
                block.appendChild(text_element)

            elif page.page_type == "image":
                image_element = document.createElement("img")
                image_element.className = "image-page"
                image_element.src = page.image_data
                image_element.alt = f"Image from PDF page {page.source_pdf_page}"
                block.appendChild(image_element)

            self.page_content.appendChild(block)
            self.page_elements.append(block)

        self.page_type.textContent = f"{len(self.reader_pages)} sections"

    # --------------------------------------------------
    # TEXT SIZE, LANGUAGES & MYMEMORY EMAIL
    # --------------------------------------------------

    def update_text_size(self, value=None):
        if value is not None:
            self.text_size = int(value)
        document.documentElement.style.setProperty("--reader-font-size", f"{self.text_size}px")
        document.getElementById("text-size-value").textContent = f"{self.text_size} px"

    def _set_select_value_if_valid(self, select_el, value):
        if not select_el or not value:
            return False
        for i in range(select_el.options.length):
            if select_el.options.item(i).value == value:
                select_el.value = value
                return True
        return False

    def restore_languages(self):
        orig_select = document.getElementById("original-language")
        tgt_select = document.getElementById("target-language")

        saved_orig = window.localStorage.getItem(ORIG_LANG_STORAGE_KEY)
        saved_tgt = window.localStorage.getItem(TGT_LANG_STORAGE_KEY)

        if self._set_select_value_if_valid(orig_select, saved_orig):
            self.original_language = saved_orig
        elif orig_select and orig_select.value:
            self.original_language = orig_select.value

        if self._set_select_value_if_valid(tgt_select, saved_tgt):
            self.target_language = saved_tgt
        elif tgt_select and tgt_select.value:
            self.target_language = tgt_select.value

    def save_languages(self):
        window.localStorage.setItem(ORIG_LANG_STORAGE_KEY, self.original_language)
        window.localStorage.setItem(TGT_LANG_STORAGE_KEY, self.target_language)

    def update_languages(self):
        orig_select = document.getElementById("original-language")
        tgt_select = document.getElementById("target-language")

        if orig_select:
            self.original_language = orig_select.value
        if tgt_select:
            self.target_language = tgt_select.value

        self.save_languages()

    def restore_email(self):
        saved_email = window.localStorage.getItem(EMAIL_STORAGE_KEY) or ""
        self.mymemory_email = saved_email.strip()
        if self.email_input:
            self.email_input.value = self.mymemory_email

    def update_email(self, value=None):
        raw = value if value is not None else (self.email_input.value if self.email_input else "")
        cleaned = (raw or "").strip()
        self.mymemory_email = cleaned
        window.localStorage.setItem(EMAIL_STORAGE_KEY, cleaned)

    # --------------------------------------------------
    # SELECTION & TRANSLATE POPUP
    # --------------------------------------------------

    def dismiss_translation(self):
        self.dismissed_for_selection = self.pending_selection_text
        self.translation_popup.hidden = True
        self.translation_popup.style.display = "none"
        self.translate_btn.hidden = True
        self.translate_btn.textContent = "Translate"
        self.translation_text.hidden = True
        self.translation_text.textContent = ""
        self.copy_btn.hidden = True
        self.copy_btn.textContent = "Copy"

    def hide_translation(self):
        self.dismissed_for_selection = ""
        self.pending_selection_text = ""
        self.translation_popup.hidden = True
        self.translation_popup.style.display = "none"
        self.translate_btn.hidden = True
        self.translate_btn.disabled = False
        self.translate_btn.textContent = "Translate"
        self.translation_text.hidden = True
        self.translation_text.textContent = ""
        self.copy_btn.hidden = True
        self.copy_btn.textContent = "Copy"

    def show_translate_button(self, selected):
        if selected == self.dismissed_for_selection:
            return
        self.pending_selection_text = selected
        self.translate_btn.hidden = False
        self.translate_btn.disabled = False
        self.translate_btn.textContent = "Translate"
        self.translation_text.hidden = True
        self.translation_text.textContent = ""
        self.copy_btn.hidden = True
        self.copy_btn.textContent = "Copy"
        self.translation_popup.hidden = False
        self.translation_popup.style.display = "flex"

    def handle_selection_change(self):
        if self.reader_screen.hidden:
            return

        if self.selection_timer is not None:
            clearTimeout(self.selection_timer)
            self.selection_timer = None

        selection = window.getSelection()
        selected = selection.toString().strip() if selection else ""

        if len(selected) < 2:
            self.hide_translation()
            return

        if selected != self.dismissed_for_selection:
            self.dismissed_for_selection = ""

        if selected == self.pending_selection_text and not self.translation_popup.hidden:
            return

        def trigger():
            self.show_translate_button(selected)

        self.selection_timer = setTimeout(create_proxy(trigger), 220)

    def _resolve_lang_pair(self):
        tgt = self.target_language or "en"
        if self.original_language and self.original_language != "auto":
            src = self.original_language
        else:
            src = "lt" if tgt == "en" else "en"
        return src, tgt

    async def translate_pending_selection(self):
        text = self.pending_selection_text
        if not text:
            return

        self.translate_btn.hidden = True
        self.translation_text.hidden = False
        self.translation_text.textContent = "Translating..."
        self.copy_btn.hidden = True
        self.copy_btn.textContent = "Copy"
        self.translation_popup.hidden = False
        self.translation_popup.style.display = "flex"

        src, tgt = self._resolve_lang_pair()

        if src.lower() == tgt.lower():
            self.translation_text.textContent = text
            self.copy_btn.hidden = False
            return

        query = quote(text[:500])
        langpair = quote(f"{src}|{tgt}")
        url = f"https://api.mymemory.translated.net/get?q={query}&langpair={langpair}"
        if self.mymemory_email and "@" in self.mymemory_email:
            url += f"&de={quote(self.mymemory_email)}"

        try:
            response = await fetch(url)
            raw_json = await response.text()
            data = json.loads(raw_json)
            translated = data.get("responseData", {}).get("translatedText", "")

            if translated:
                self.translation_text.textContent = translated
                self.copy_btn.hidden = False
            else:
                self.translation_text.textContent = "No translation available."
                self.copy_btn.hidden = True
        except Exception as exc:
            self.translation_text.textContent = f"Translation error: {exc}"
            self.copy_btn.hidden = True

    async def copy_translation(self):
        text = self.translation_text.textContent or ""
        if not text:
            return
        try:
            await navigator.clipboard.writeText(text)
            self.copy_btn.textContent = "Copied!"
        except Exception:
            self.copy_btn.textContent = "Copy failed"

    def return_to_upload(self):
        self.save_reading_position()
        self.stop_auto_save()

        self.pdf_bytes = None
        self.reader_pages = []
        self.page_elements = []
        self.hide_translation()

        self.reader_screen.hidden = True
        self.upload_screen.hidden = False
        self.page_content.innerHTML = ""
        document.getElementById("pdf-upload").value = ""
        self.upload_status.textContent = ""
        self.render_saved_documents()


app = ReaderApp()


@when("change", "#pdf-upload")
async def upload_handler(event):
    file = event.target.files.item(0)
    await app.upload(file)


@when("click", "#back-button")
def back_handler(event):
    app.return_to_upload()


@when("input", "#text-size")
def text_size_handler(event):
    app.update_text_size(event.target.value)


@when("change", "#original-language")
def original_language_handler(event):
    app.update_languages()


@when("change", "#target-language")
def target_language_handler(event):
    app.update_languages()


@when("input", "#mymemory-email")
def email_input_handler(event):
    app.update_email(event.target.value)


@when("selectionchange", document)
def selection_handler(event):
    app.handle_selection_change()


@when("click", "#translate-popup-btn")
async def translate_btn_handler(event):
    await app.translate_pending_selection()


@when("click", "#copy-translation-btn")
async def copy_btn_handler(event):
    await app.copy_translation()


@when("click", "#close-translation-btn")
def close_btn_handler(event):
    app.dismiss_translation()