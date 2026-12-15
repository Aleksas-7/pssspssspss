# PsssPsssPss

**PsssPsssPss** is a minimalist, privacy-first, client-side PDF reader and language-learning companion built to run entirely in the browser on static hosting (such as GitHub Pages).

---

## Vision & Concept

Reading foreign-language books and documents is one of the best ways to acquire a new language, yet constantly switching between a PDF viewer and a dictionary breaks immersion. 

PsssPsssPss solves this by transforming static PDFs into a clean, customizable, book-like reading space directly in the browser—with zero backend servers or cloud uploads.

### Core Features (Current)
* **100% Client-Side Processing:** Built on [PyScript](https://pyscript.net/) and `pypdf`, all PDF parsing, text reflow, and image extraction happen locally in browser memory. Your documents never leave your device.
* **Smart Text Reflow:** Automatically merges hard-wrapped PDF lines into clean, readable paragraphs while preserving intentional line breaks, headings, and lists.
* **Embedded Image Support:** Extracts images from PDF pages and presents them inline within the reading flow.
* **Portable Reading Progress:** Saves your exact reading position directly inside the PDF's custom metadata (`/PsssPsssPssReaderPage`) and exports an updated `_progress.pdf` file—no accounts, cookies, or local database lock-in required.
* **Distraction-Free Typography:** Paper-inspired UI with adjustable font sizes, responsive mobile support, and click-zone page navigation.

### Roadmap (Planned)
* **Instant Selection Translation:** Highlight any word, phrase, or sentence while reading to automatically translate it from the document's **Original Language** into your **Target Language**.
* **Contextual Vocabulary Aids:** Lightweight inline popovers/tooltips for definitions and translations without losing your place on the page.

---

## Tech Stack

* **Frontend:** Semantic HTML5, CSS3 (Custom Properties, Flexbox, responsive design)
* **Client-Side Python Runtime:** PyScript (`2026.7.3`) / Pyodide
* **PDF Engine:** `pypdf` (pure Python PDF parsing, image extraction, and metadata manipulation)
* **Hosting:** Static web hosting compatible (GitHub Pages, Netlify, Cloudflare Pages, etc.)

---

## Running Locally

Because PyScript fetches Python modules via HTTP `fetch`, opening `index.html` directly via `file://` will trigger CORS restrictions. Serve the directory with any local static HTTP server:

```bash
# Using Python's built-in HTTP server
python -m http.server 8000