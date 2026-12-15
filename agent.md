

## 1. Project Overview & Architectural Constraints

* **Runtime Environment:** This is a **100% static, serverless web application**. Python runs in the browser via **PyScript (Pyodide/WebAssembly)**, not on a backend server.
* **Package Constraints:** Only pure-Python packages or packages pre-compiled for Pyodide can be added to `pyscript.toml`. Heavy native C-extension libraries (e.g., `PyMuPDF`/`fitz`, `pdfplumber` with native deps) will fail in the browser. Stick to `pypdf` and standard library modules unless verified in Pyodide.
* **Relative Paths Only:** The app is designed for static hosts like GitHub Pages (which often serve from a subpath like `/pssspssspss/`). **Never** use root-relative paths starting with `/` (e.g., `/cod/main.py` or `/style/style.css`) in HTML or `pyscript.toml`. Always use `./`.
* **No CORS / `file://` execution:** PyScript requires an HTTP server to fetch files listed in `pyscript.toml`.

---

## 2. Folder Structure

```text
pssspssspss/
├── cod/                    # Python application package (fetched into Pyodide VFS)
│   ├── __init__.py         # Package marker
│   ├── main.py             # Entry point, ReaderApp state controller, DOM event bindings
│   ├── models.py           # Data structures (ReaderPage dataclass)
│   ├── page_builder.py     # Text reflow algorithm and pagination/chunking logic
│   ├── pdf_reader.py       # pypdf wrapper for text/image extraction & HTML console logging
│   └── progress.py         # Reading/writing custom PDF metadata for portable progress
├── style/
│   └── style.css           # Global styles, CSS variables, upload & reader view layouts
├── index.html              # Single-page app shell (Upload screen + Reader screen)
└── pyscript.toml           # PyScript dependency list and VFS file fetch manifest