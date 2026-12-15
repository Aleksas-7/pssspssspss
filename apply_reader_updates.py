#!/usr/bin/env python3
# One-shot PsssPsssPss updater. Run from the project root:
#   python apply_reader_updates.py
# Existing target files are backed up once as *.bak.

from pathlib import Path
import shutil
import sys

ROOT = Path.cwd()
INDEX = ROOT / "index.html"
MAIN = ROOT / "cod" / "main.py"
CSS = ROOT / "style" / "style.css"
TRANSLATION = ROOT / "translation.js"

def backup(path):
    backup_path = path.with_suffix(path.suffix + ".bak")
    if path.exists() and not backup_path.exists():
        shutil.copy2(path, backup_path)

def replace_required(text, old, new, description):
    if new in text:
        return text
    if old not in text:
        raise RuntimeError(f"Could not find expected section: {description}")
    return text.replace(old, new, 1)

def update_index(text):
    text = replace_required(text,
        '<label for="pdf-upload" class="upload-box">',
        '<label for="pdf-upload" class="upload-box" aria-disabled="true">',
        "upload label")
    text = replace_required(text,
        '                    accept=".pdf,application/pdf"\n                    hidden',
        '                    accept=".pdf,application/pdf"\n                    disabled\n                    hidden',
        "PDF input")
    popup = '''            <div id="translation-popup" class="translation-popup" role="status"
                 aria-live="polite" hidden>
                <div class="translation-popup-header">
                    <span id="translation-label">Translation</span>
                    <button id="translation-close" type="button" aria-label="Close translation">×</button>
                </div>
                <div id="translation-original" class="translation-original"></div>
                <div id="translation-result" class="translation-result"></div>
            </div>

'''
    if 'id="translation-popup"' not in text:
        text = replace_required(text,
            '        <section id="reader-screen" hidden>',
            popup + '        <section id="reader-screen" hidden>',
            "translation popup insertion point")
    if 'src="./translation.js"' not in text:
        text = replace_required(text,
            '    <script type="py" src="./cod/main.py" config="./pyscript.toml"></script>',
            '    <script src="./translation.js" defer></script>\n'
            '    <script type="py" src="./cod/main.py" config="./pyscript.toml"></script>',
            "script insertion point")
    return text

def update_main(text):
    text = replace_required(text,
        'from js import document, Blob, URL, Uint8Array',
        'from js import document, window, Blob, URL, Uint8Array',
        "JavaScript imports")
    text = replace_required(text,
        'from cod.progress import PDFProgress\n', '',
        "legacy PDF progress import")
    text = replace_required(text,
        '        self.save_button = document.getElementById(\n'
        '            "save-button"\n'
        '        )',
        '        self.save_button = document.getElementById(\n'
        '            "save-button"\n'
        '        )\n'
        '        self.pdf_upload = document.getElementById("pdf-upload")\n'
        '        self.upload_label = document.querySelector(\'label[for="pdf-upload"]\')\n'
        '        # This module runs only after the PyScript runtime is ready.\n'
        '        self.pdf_upload.disabled = False\n'
        '        self.upload_label.setAttribute("aria-disabled", "false")\n'
        '        document.body.classList.add("pyscript-ready")',
        "ReaderApp initialization")
    text = replace_required(text,
        '            # Read previously saved progress.\n'
        '            saved_page, saved_pdf_page = (\n'
        '                PDFProgress.read_progress(self.pdf_bytes)\n'
        '            )\n\n',
        '', "old PDF metadata progress read")
    text = replace_required(text,
        '            # Restore saved position.\n'
        '            self.current_page = min(\n'
        '                saved_page,\n'
        '                self.total_pages - 1\n'
        '            )\n\n'
        '            self.upload_screen.hidden = True\n'
        '            self.reader_screen.hidden = False\n\n'
        '            self.show_page(self.current_page)',
        '            # Restore by searching for the saved text excerpt.\n'
        '            restored_page = self.find_saved_position()\n'
        '            self.current_page = -1\n\n'
        '            self.upload_screen.hidden = True\n'
        '            self.reader_screen.hidden = False\n\n'
        '            self.show_page(restored_page)',
        "old position restoration")
    text = replace_required(text,
        '        self.current_page = index\n\n'
        '        page = self.reader_pages[index]',
        '        self.current_page = index\n\n'
        '        reader_view = document.getElementById("reader-page")\n'
        '        reader_view.scrollTop = 0\n\n'
        '        page = self.reader_pages[index]',
        "page display setup")
    text = replace_required(text,
        '        self.update_text_size()\n\n'
        '    # --------------------------------------------------\n'
        '    # NAVIGATION',
        '        self.update_text_size()\n'
        '        self.save_reading_position()\n\n'
        '    # --------------------------------------------------\n'
        '    # NAVIGATION',
        "save position after page render")

    start = text.find('    # --------------------------------------------------\n    # SAVE PROGRESS INTO PDF')
    end = text.find('    # --------------------------------------------------\n    # RETURN TO UPLOAD SCREEN', start)
    if start >= 0 and end >= 0:
        replacement = '''    # --------------------------------------------------
    # LOCAL READING POSITION
    # --------------------------------------------------

    def _progress_key(self):
        return "pssspssspss:reading-position:" + self.file_name

    def _page_excerpt(self, page_index):
        if page_index < 0 or page_index >= len(self.reader_pages):
            return ""
        page = self.reader_pages[page_index]
        if page.page_type != "text" or not page.text:
            return ""
        content = page.text
        reader_view = document.getElementById("reader-page")
        max_scroll = max(0, int(reader_view.scrollHeight) - int(reader_view.clientHeight))
        ratio = (float(reader_view.scrollTop) / max_scroll) if max_scroll else 0.0
        center = min(len(content), max(0, int(ratio * len(content))))
        start = max(0, center - 50)
        return " ".join(content[start:start + 100].split())

    def save_reading_position(self):
        if not self.reader_pages or self.current_page < 0:
            return
        try:
            import json
            payload = {
                "excerpt": self._page_excerpt(self.current_page),
                "page_index": self.current_page,
            }
            window.localStorage.setItem(self._progress_key(), json.dumps(payload))
        except Exception as error:
            print(f"Could not save reading position: {error}")

    def find_saved_position(self):
        try:
            import json
            raw = window.localStorage.getItem(self._progress_key())
            if not raw:
                return 0
            saved = json.loads(raw)
            excerpt = " ".join(str(saved.get("excerpt", "")).split())
            fallback = int(saved.get("page_index", 0))
            if excerpt:
                for index, page in enumerate(self.reader_pages):
                    if page.page_type == "text" and page.text:
                        if excerpt in " ".join(page.text.split()):
                            return index
            return max(0, min(fallback, self.total_pages - 1))
        except Exception as error:
            print(f"Could not restore reading position: {error}")
            return 0

'''
        text = text[:start] + replacement + text[end:]
    elif 'def save_reading_position' not in text:
        raise RuntimeError("Could not locate legacy PDF save section")

    text = replace_required(text,
        '    def save_handler(event):\n\n        app.save_progress()',
        '    def save_handler(event):\n\n'
        '        app.save_reading_position()\n'
        '        app.page_type.textContent = "Reading position saved in this browser."',
        "save button handler")
    return text

def update_css(text):
    addition = '''
/* Upload is unavailable until PyScript initializes the Python application. */
.upload-box[aria-disabled="true"] {
    opacity: 0.55;
    cursor: not-allowed;
    pointer-events: none;
}

/* Selection translation popup */
.translation-popup {
    position: fixed;
    z-index: 1000;
    top: 14px;
    left: 50%;
    transform: translateX(-50%);
    width: min(680px, calc(100vw - 28px));
    max-height: min(42vh, 320px);
    overflow-y: auto;
    padding: 14px 18px;
    background: #fffefa;
    color: #282828;
    border: 1px solid #e5e2dc;
    border-radius: 10px;
    box-shadow: 0 8px 32px #00000020;
    font-family: system-ui, sans-serif;
}
.translation-popup-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 8px;
    color: #777;
    font-size: 12px;
}
.translation-popup-header button {
    border: 0;
    background: transparent;
    color: #555;
    font-size: 23px;
    line-height: 1;
    cursor: pointer;
}
.translation-original {
    margin-bottom: 7px;
    color: #777;
    font-size: 13px;
    overflow-wrap: anywhere;
}
.translation-result {
    font-size: 16px;
    line-height: 1.5;
    overflow-wrap: anywhere;
}
.translation-popup.is-loading .translation-result {
    color: #888;
    font-style: italic;
}
'''
    if '.translation-popup {' not in text:
        text += '\n' + addition
    return text

TRANSLATION_JS = r'''(() => {
    "use strict";
    const MIN_CHARS = 2;
    const DEBOUNCE_MS = 220;
    const popup = document.getElementById("translation-popup");
    if (!popup) return;

    const originalNode = document.getElementById("translation-original");
    const resultNode = document.getElementById("translation-result");
    const labelNode = document.getElementById("translation-label");
    const closeButton = document.getElementById("translation-close");
    let debounceTimer = null;
    let requestNumber = 0;
    let lastSelection = "";

    function hidePopup() {
        popup.hidden = true;
        popup.classList.remove("is-loading");
    }
    closeButton?.addEventListener("click", hidePopup);

    function getLanguagePair() {
        const source = document.getElementById("original-language")?.value || "auto";
        const target = document.getElementById("target-language")?.value || "en";
        // MyMemory requires a concrete source language; auto currently defaults to English.
        return `${source === "auto" ? "en" : source}|${target}`;
    }

    async function translateSelection(selectedText, currentRequest) {
        const [source, target] = getLanguagePair().split("|");
        popup.hidden = false;
        popup.classList.add("is-loading");
        labelNode.textContent = `Translation · ${source.toUpperCase()} → ${target.toUpperCase()}`;
        originalNode.textContent = selectedText;
        resultNode.textContent = "Translating…";

        const endpoint = new URL("https://api.mymemory.translated.net/get");
        endpoint.searchParams.set("q", selectedText);
        endpoint.searchParams.set("langpair", `${source}|${target}`);
        try {
            const response = await fetch(endpoint.toString());
            if (!response.ok) throw new Error(`Translation service returned ${response.status}`);
            const data = await response.json();
            if (currentRequest !== requestNumber) return;
            const translated = data?.responseData?.translatedText;
            if (!translated) throw new Error(data?.responseDetails || "No translation returned");
            resultNode.textContent = translated;
            popup.classList.remove("is-loading");
        } catch (error) {
            if (currentRequest !== requestNumber) return;
            resultNode.textContent = `Translation unavailable: ${error.message}`;
            popup.classList.remove("is-loading");
        }
    }

    function handleSelection() {
        window.clearTimeout(debounceTimer);
        const selection = window.getSelection();
        const text = selection ? selection.toString().trim().replace(/\s+/g, " ") : "";
        const anchor = selection?.anchorNode;
        const focus = selection?.focusNode;
        const reader = document.getElementById("page-content");
        if (!text || text.length < MIN_CHARS || !reader ||
            !anchor || !focus || !reader.contains(anchor) || !reader.contains(focus)) {
            return;
        }
        if (text === lastSelection) return;
        lastSelection = text;
        const thisRequest = ++requestNumber;
        debounceTimer = window.setTimeout(() => {
            const current = window.getSelection()?.toString().trim().replace(/\s+/g, " ") || "";
            if (current === text) translateSelection(text, thisRequest);
        }, DEBOUNCE_MS);
    }

    document.addEventListener("selectionchange", handleSelection);
    document.addEventListener("pointerdown", (event) => {
        if (!popup.contains(event.target) &&
            !document.getElementById("page-content")?.contains(event.target)) {
            hidePopup();
            lastSelection = "";
        }
    });
})();
'''

def main():
    missing = [str(p.relative_to(ROOT)) for p in (INDEX, MAIN, CSS) if not p.exists()]
    if missing:
        print("Run this script from the project root. Missing: " + ", ".join(missing), file=sys.stderr)
        sys.exit(1)
    for path in (INDEX, MAIN, CSS):
        backup(path)
    new_index = update_index(INDEX.read_text(encoding="utf-8"))
    new_main = update_main(MAIN.read_text(encoding="utf-8"))
    new_css = update_css(CSS.read_text(encoding="utf-8"))
    INDEX.write_text(new_index, encoding="utf-8")
    MAIN.write_text(new_main, encoding="utf-8")
    CSS.write_text(new_css, encoding="utf-8")
    if TRANSLATION.exists():
        backup(TRANSLATION)
    TRANSLATION.write_text(TRANSLATION_JS, encoding="utf-8")
    print("PsssPsssPss updated successfully.")
    print("Updated: index.html, cod/main.py, style/style.css")
    print("Created: translation.js")
    print("Original files backed up as *.bak where applicable.")
    print("Start with your usual HTTP server, e.g. python -m http.server 8000.")

if __name__ == "__main__":
    main()
