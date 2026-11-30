from __future__ import annotations

import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app import __version__, theme
from app.engines import excel_engine, image_engine, pdf_engine, powerpoint_engine, word_engine
from app.engines.output_manager import get_output_directory
from app.settings import APP_ICON_PATH, APP_NAME, IMAGE_EXTENSIONS


@dataclass(frozen=True)
class Tool:
    name: str
    category: str
    extensions: tuple[str, ...]
    multiple: bool
    output: str
    extension: str
    operation: str
    options: tuple[str, ...] = ()


TOOLS = [
    Tool("Image to PDF", "PDF Tools", tuple(sorted(IMAGE_EXTENSIONS)), True, "file", ".pdf", "image_to_pdf"),
    Tool("Multiple Images to One PDF", "PDF Tools", tuple(sorted(IMAGE_EXTENSIONS)), True, "file", ".pdf", "image_to_pdf"),
    Tool("PDF to JPG", "PDF Tools", (".pdf",), False, "folder", "", "pdf_to_jpg", ("password", "dpi")),
    Tool("PDF to PNG", "PDF Tools", (".pdf",), False, "folder", "", "pdf_to_png", ("password", "dpi")),
    Tool("PDF to PowerPoint", "PDF Tools", (".pdf",), False, "file", ".pptx", "pdf_to_ppt", ("password", "dpi")),
    Tool("Merge PDF", "PDF Tools", (".pdf",), True, "file", ".pdf", "merge_pdf", ("password",)),
    Tool("Split PDF", "PDF Tools", (".pdf",), False, "folder", "", "split_pdf", ("password",)),
    Tool("Compress PDF", "PDF Tools", (".pdf",), False, "file", ".pdf", "compress_pdf", ("password",)),
    Tool("Rotate PDF", "PDF Tools", (".pdf",), False, "file", ".pdf", "rotate_pdf", ("password", "rotation")),
    Tool("PDF to Word", "PDF Tools", (".pdf",), False, "file", ".docx", "pdf_to_word", ("password",)),
    Tool("PDF to Excel", "PDF Tools", (".pdf",), False, "file", ".xlsx", "pdf_to_excel", ("password",)),
    Tool("PDF to Editable PowerPoint", "PDF Tools", (".pdf",), False, "file", ".pptx", "pdf_to_editable_ppt", ("password",)),
    Tool("PDF to TXT", "PDF Tools", (".pdf",), False, "file", ".txt", "pdf_to_txt", ("password",)),
    Tool("PDF to HTML", "PDF Tools", (".pdf",), False, "file", ".html", "pdf_to_html", ("password",)),
    Tool("Image Compressor", "Image Tools", tuple(sorted(IMAGE_EXTENSIONS)), False, "file", ".jpg", "compress_image", ("quality",)),
    Tool("Image Resizer", "Image Tools", tuple(sorted(IMAGE_EXTENSIONS)), False, "file", ".jpg", "resize_image", ("width", "height", "quality")),
    Tool("JPG to PNG", "Image Tools", (".jpg", ".jpeg"), True, "folder", "", "jpg_to_png"),
    Tool("PNG to JPG", "Image Tools", (".png",), True, "folder", "", "png_to_jpg"),
    Tool("Word to PDF", "Word Tools", (".docx",), False, "file", ".pdf", "word_to_pdf"),
    Tool("Excel to PDF", "Excel Tools", (".xlsx", ".xlsm"), False, "file", ".pdf", "excel_to_pdf"),
    Tool("Excel to CSV", "Excel Tools", (".xlsx", ".xlsm"), False, "file", ".csv", "excel_to_csv"),
    Tool("PowerPoint to PDF", "PowerPoint Tools", (".pptx",), False, "file", ".pdf", "ppt_to_pdf"),
    Tool("PowerPoint to Images", "PowerPoint Tools", (".pptx",), False, "folder", "", "ppt_to_images"),
]

CATEGORIES = ("PDF Tools", "Image Tools", "Word Tools", "Excel Tools", "PowerPoint Tools")
CATEGORY_INFO = {
    "PDF Tools": ("PDF", "Convert, merge, split and compress PDFs.", "#e9efff", "#315fca"),
    "Image Tools": ("IMG", "Convert, resize and compress images.", "#e8f5ee", "#21865c"),
    "Word Tools": ("DOC", "Convert and manage Word documents.", "#eaf2fb", "#3975b9"),
    "Excel Tools": ("XLS", "Convert spreadsheets and extract tables.", "#e9f5ee", "#16845b"),
    "PowerPoint Tools": ("PPT", "Create and convert presentations.", "#fff1e8", "#c56a32"),
}
TOOL_DESCRIPTIONS = {
    "Image to PDF": "Turn one or more images into a PDF.",
    "Multiple Images to One PDF": "Combine selected pictures into one PDF.",
    "PDF to JPG": "Save each PDF page as a JPG image.",
    "PDF to PNG": "Save each PDF page as a PNG image.",
    "PDF to PowerPoint": "Make a PowerPoint with a faithful image of every PDF page.",
    "Merge PDF": "Join multiple PDF files into one document.",
    "Split PDF": "Save each page of a PDF as a separate file.",
    "Compress PDF": "Reduce PDF file size where possible.",
    "Rotate PDF": "Rotate every page in a PDF.",
    "PDF to Word": "Extract PDF text into an editable Word document.",
    "PDF to Excel": "Extract detected tables and text into Excel.",
    "PDF to Editable PowerPoint": "Rebuild PDF text as editable slide content.",
    "PDF to TXT": "Extract searchable text from a PDF.",
    "PDF to HTML": "Export PDF page text to a simple HTML file.",
    "Image Compressor": "Save a smaller, compressed copy of an image.",
    "Image Resizer": "Resize an image to fit your chosen dimensions.",
    "JPG to PNG": "Convert JPG images to PNG format.",
    "PNG to JPG": "Convert PNG images to JPG format.",
    "Word to PDF": "Export a Word document as a PDF.",
    "Excel to PDF": "Export workbook sheets as a PDF.",
    "Excel to CSV": "Export the active worksheet as a CSV file.",
    "PowerPoint to PDF": "Export slide text and basic content to PDF.",
    "PowerPoint to Images": "Create image previews of presentation slides.",
}


class Dashboard:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_NAME)
        self.root.iconbitmap(str(APP_ICON_PATH))
        self.root.geometry("1080x760")
        self.root.minsize(860, 650)
        self.root.configure(bg=theme.BACKGROUND)

        self.selected_tool: Tool | None = None
        self.current_category = ""
        self.current_view = "home"
        self.inputs: list[Path] = []
        self.output_dir = get_output_directory()
        self.output_name = tk.StringVar()
        self.search = tk.StringVar()
        self.search_placeholder = "Search tools..."
        self.option_vars: dict[str, tk.StringVar] = {}
        self.status = tk.StringVar(value="Ready when you are.")
        self.is_running = False
        self.advanced_expanded = False
        self.conversion_controls: list[tk.Widget] = []

        self._configure_styles()
        self._build_shell()
        self.search.trace_add("write", self._refresh_home_results)
        self._show_home()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=theme.BACKGROUND)
        style.configure("Card.TFrame", background=theme.SURFACE)
        style.configure("TLabel", background=theme.BACKGROUND, foreground=theme.TEXT, font=(theme.FONT, 10))
        style.configure("PageTitle.TLabel", background=theme.BACKGROUND, foreground=theme.TEXT, font=(theme.FONT, 24, "bold"))
        style.configure("SectionTitle.TLabel", background=theme.BACKGROUND, foreground=theme.TEXT, font=(theme.FONT, 15, "bold"))
        style.configure("CardTitle.TLabel", background=theme.SURFACE, foreground=theme.TEXT, font=(theme.FONT, 12, "bold"))
        style.configure("Muted.TLabel", background=theme.BACKGROUND, foreground=theme.MUTED, font=(theme.FONT, 9))
        style.configure("CardMuted.TLabel", background=theme.SURFACE, foreground=theme.MUTED, font=(theme.FONT, 9))
        style.configure("Primary.TButton", font=(theme.FONT, 11, "bold"), foreground="white", background=theme.ACCENT, padding=(18, 12), borderwidth=0)
        style.map("Primary.TButton", background=[("active", theme.ACCENT_HOVER), ("disabled", "#aab7d0")])
        style.configure("TButton", font=(theme.FONT, 9), padding=(10, 7))
        style.configure("TEntry", padding=8)
        style.configure("Horizontal.TProgressbar", troughcolor="#e8edf5", background=theme.ACCENT, bordercolor="#e8edf5")

    def _build_shell(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = tk.Frame(self.root, bg=theme.SURFACE, height=76)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)
        icon = tk.Label(
            header, text="OF", bg=theme.ACCENT, fg="white",
            font=(theme.FONT, 12, "bold"), width=4, height=2,
        )
        icon.grid(row=0, column=0, rowspan=2, padx=(30, 12), pady=15)
        tk.Label(header, text=APP_NAME, bg=theme.SURFACE, fg=theme.TEXT, font=(theme.FONT, 14, "bold")).grid(row=0, column=1, sticky="sw", pady=(15, 0))
        tk.Label(header, text="Simple tools for your everyday files", bg=theme.SURFACE, fg=theme.MUTED, font=(theme.FONT, 9)).grid(row=1, column=1, sticky="nw", pady=(1, 15))
        self.settings_button = ttk.Button(header, text="⚙  Settings", command=self._show_settings)
        self.settings_button.grid(row=0, column=2, rowspan=2, padx=28)

        self.content = ttk.Frame(self.root, padding=(42, 30, 42, 24))
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        footer = tk.Frame(self.root, bg=theme.SURFACE, height=38)
        footer.grid(row=2, column=0, sticky="ew")
        footer.grid_propagate(False)
        tk.Label(footer, text="●  Offline & Private", bg=theme.SURFACE, fg=theme.SUCCESS, font=(theme.FONT, 9, "bold")).pack(side="left", padx=30, pady=9)
        tk.Label(footer, text=f"Version {__version__}", bg=theme.SURFACE, fg=theme.MUTED, font=(theme.FONT, 9)).pack(side="right", padx=30, pady=9)

    def _clear_content(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()

    def _show_home(self) -> None:
        if self.is_running:
            return
        self.current_view = "home"
        self._clear_content()
        page = ttk.Frame(self.content)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(3, weight=1)

        ttk.Label(page, text="What would you like to convert?", style="PageTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(page, text="Choose a category or search for a tool to get started.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(5, 18))

        search_box = tk.Frame(page, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        search_box.grid(row=2, column=0, sticky="ew", pady=(0, 20))
        tk.Label(search_box, text="⌕", bg=theme.SURFACE, fg=theme.MUTED, font=(theme.FONT, 17)).pack(side="left", padx=(12, 4))
        self.search_entry = ttk.Entry(search_box, textvariable=self.search)
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 12), pady=5)
        self.search_entry.bind("<FocusIn>", self._clear_search_placeholder)
        self.search_entry.bind("<FocusOut>", self._restore_search_placeholder)
        if not self.search.get():
            self.search_entry.insert(0, self.search_placeholder)
            self.search_entry.configure(foreground=theme.MUTED)

        self.home_results = ttk.Frame(page)
        self.home_results.grid(row=3, column=0, sticky="nsew")
        self.home_results.grid_columnconfigure(0, weight=1)
        self.home_results.grid_rowconfigure(0, weight=1)
        self._refresh_home_results()

    def _clear_search_placeholder(self, _event=None) -> None:
        if self.search.get() == self.search_placeholder:
            self.search_entry.delete(0, "end")
            self.search_entry.configure(foreground=theme.TEXT)

    def _restore_search_placeholder(self, _event=None) -> None:
        if not self.search.get().strip():
            self.search_entry.insert(0, self.search_placeholder)
            self.search_entry.configure(foreground=theme.MUTED)

    def _refresh_home_results(self, *_args) -> None:
        if self.current_view != "home" or not hasattr(self, "home_results"):
            return
        for child in self.home_results.winfo_children():
            child.destroy()
        query = self.search.get().strip().casefold()
        if query and query != self.search_placeholder.casefold():
            matches = [tool for tool in TOOLS if query in tool.name.casefold() or query in TOOL_DESCRIPTIONS[tool.name].casefold()]
            if not matches:
                ttk.Label(self.home_results, text="No matching tools. Try a different search.", style="Muted.TLabel").grid(row=0, column=0, sticky="nw", pady=20)
                return
            self._render_tool_cards(self.home_results, matches)
            return

        for column in range(3):
            self.home_results.grid_columnconfigure(column, weight=1, uniform="category")
        for index, category in enumerate(CATEGORIES):
            row, column = divmod(index, 3)
            card = self._make_category_card(self.home_results, category)
            card.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
        for row in range(2):
            self.home_results.grid_rowconfigure(row, weight=1, uniform="category")

    def _make_category_card(self, parent: tk.Widget, category: str) -> tk.Frame:
        mark, description, tint, color = CATEGORY_INFO[category]
        card = self._card(parent)
        card.configure(cursor="hand2")
        top = tk.Frame(card, bg=theme.SURFACE)
        top.pack(fill="x", padx=18, pady=(17, 7))
        tk.Label(top, text=mark, bg=tint, fg=color, font=(theme.FONT, 9, "bold"), padx=8, pady=6).pack(side="left")
        ttk.Label(top, text=category, style="CardTitle.TLabel").pack(side="left", padx=10)
        ttk.Label(card, text=description, style="CardMuted.TLabel", wraplength=230, justify="left").pack(anchor="w", padx=18, pady=(3, 12))
        ttk.Button(card, text="View tools  ›", command=lambda name=category: self._show_category(name)).pack(anchor="w", padx=14, pady=(0, 12))
        self._bind_click(card, lambda name=category: self._show_category(name))
        return card

    def _show_category(self, category: str) -> None:
        if self.is_running:
            return
        self.current_category = category
        self.current_view = "category"
        self._clear_content()
        page = ttk.Frame(self.content)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(2, weight=1)

        ttk.Button(page, text="‹  All categories", command=self._show_home).grid(row=0, column=0, sticky="w", pady=(0, 12))
        ttk.Label(page, text=category, style="PageTitle.TLabel").grid(row=1, column=0, sticky="w")
        tools = [tool for tool in TOOLS if tool.category == category]
        self._render_tool_cards(page, tools, row=2)

    def _render_tool_cards(self, parent: tk.Widget, tools: list[Tool], row: int = 0) -> None:
        container = tk.Frame(parent, bg=theme.BACKGROUND)
        container.grid(row=row, column=0, sticky="nsew", pady=(12, 0))
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)
        canvas = tk.Canvas(container, bg=theme.BACKGROUND, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=theme.BACKGROUND)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        if len(tools) > 6:
            scrollbar.pack(side="right", fill="y")
        inner.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        for column in range(2):
            inner.grid_columnconfigure(column, weight=1, uniform="tool")
        for index, tool in enumerate(tools):
            tool_row, column = divmod(index, 2)
            card = self._make_tool_card(inner, tool)
            card.grid(row=tool_row, column=column, sticky="nsew", padx=7, pady=7)
            inner.grid_rowconfigure(tool_row, weight=1, uniform="tool")

    def _make_tool_card(self, parent: tk.Widget, tool: Tool) -> tk.Frame:
        mark, _description, tint, color = CATEGORY_INFO[tool.category]
        card = self._card(parent)
        top = tk.Frame(card, bg=theme.SURFACE)
        top.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(top, text=mark, bg=tint, fg=color, font=(theme.FONT, 8, "bold"), padx=7, pady=5).pack(side="left")
        ttk.Label(top, text=tool.name, style="CardTitle.TLabel").pack(side="left", padx=9)
        ttk.Label(card, text=TOOL_DESCRIPTIONS[tool.name], style="CardMuted.TLabel", wraplength=380, justify="left").pack(anchor="w", padx=16, pady=(4, 9))
        ttk.Button(card, text="Open", command=lambda item=tool: self._open_tool(item)).pack(anchor="e", padx=12, pady=(0, 10))
        return card

    def _show_settings(self) -> None:
        if self.is_running:
            return
        self.current_view = "settings"
        self._clear_content()
        page = ttk.Frame(self.content)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        ttk.Button(page, text="‹  Home", command=self._show_home).grid(row=0, column=0, sticky="w", pady=(0, 12))
        ttk.Label(page, text="Settings", style="PageTitle.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 18))

        folder_card = self._card(page)
        folder_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(folder_card, text="Default output folder", style="CardTitle.TLabel").pack(anchor="w", padx=18, pady=(17, 5))
        ttk.Label(folder_card, text="Converted files will be saved here unless you choose another folder.", style="CardMuted.TLabel").pack(anchor="w", padx=18, pady=(0, 10))
        row = ttk.Frame(folder_card, style="Card.TFrame")
        row.pack(fill="x", padx=18, pady=(0, 17))
        row.grid_columnconfigure(0, weight=1)
        self.settings_output_label = ttk.Label(row, text=str(self.output_dir), style="CardMuted.TLabel")
        self.settings_output_label.grid(row=0, column=0, sticky="w")
        ttk.Button(row, text="Choose folder", command=self._browse_settings_output).grid(row=0, column=1, sticky="e")

        privacy_card = self._card(page)
        privacy_card.grid(row=3, column=0, sticky="ew", pady=8)
        ttk.Label(privacy_card, text="Offline & Private", style="CardTitle.TLabel").pack(anchor="w", padx=18, pady=(17, 5))
        ttk.Label(privacy_card, text="Your files are processed on this device. No uploads, online APIs, or analytics are used.", style="CardMuted.TLabel", wraplength=750).pack(anchor="w", padx=18, pady=(0, 17))

    def _browse_settings_output(self) -> None:
        chosen = filedialog.askdirectory(title="Choose default output folder", initialdir=self.output_dir)
        if chosen:
            self.output_dir = Path(chosen)
            self.settings_output_label.configure(text=str(self.output_dir))

    def _open_tool(self, tool: Tool) -> None:
        if self.is_running:
            return
        if tool != self.selected_tool:
            self.inputs.clear()
        self.selected_tool = tool
        self.current_view = "conversion"
        self.advanced_expanded = False
        self.output_name.set(self._default_output_name(tool))
        self.status.set("Ready when you are.")
        self._clear_content()
        page = ttk.Frame(self.content)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(3, weight=1)

        ttk.Button(page, text=f"‹  {tool.category}", command=lambda: self._show_category(tool.category)).grid(row=0, column=0, sticky="w", pady=(0, 10))
        ttk.Label(page, text=tool.name, style="PageTitle.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(page, text=self._description(tool), style="Muted.TLabel", wraplength=850).grid(row=2, column=0, sticky="w", pady=(5, 18))

        form = self._card(page)
        form.grid(row=3, column=0, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)
        ttk.Label(form, text="Choose your source file" if not tool.multiple else "Choose your source files", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w", padx=20, pady=(18, 4))
        ttk.Label(form, text="Your originals will stay unchanged.", style="CardMuted.TLabel").grid(row=1, column=0, sticky="w", padx=20)

        input_area = tk.Frame(form, bg="#f8faff", highlightthickness=1, highlightbackground=theme.BORDER)
        input_area.grid(row=2, column=0, sticky="ew", padx=20, pady=(12, 14))
        input_area.grid_columnconfigure(0, weight=1)
        self.select_button = ttk.Button(input_area, text=self._select_button_text(tool), command=self._browse_inputs)
        self.select_button.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6), ipady=5)
        self.clear_button = ttk.Button(input_area, text="Clear selection", command=self._clear_inputs)
        self.clear_button.grid(row=0, column=1, padx=(0, 12), pady=(12, 6))
        self.input_list = tk.Listbox(input_area, height=2, borderwidth=0, highlightthickness=0, bg="#f8faff", fg=theme.TEXT, font=(theme.FONT, 9), selectbackground="#dce6fc")
        self.input_list.grid(row=1, column=0, columnspan=2, sticky="ew", padx=13, pady=(0, 7))
        self.input_summary = ttk.Label(input_area, text="No file selected", style="CardMuted.TLabel")
        self.input_summary.grid(row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 10))
        self._update_input_list()

        output_row = ttk.Frame(form, style="Card.TFrame")
        output_row.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 8))
        output_row.grid_columnconfigure(1, weight=1)
        ttk.Label(output_row, text="Output folder").grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.output_display = ttk.Label(output_row, text=str(self.output_dir), style="CardMuted.TLabel")
        self.output_display.grid(row=0, column=1, sticky="w")
        self.choose_output_button = ttk.Button(output_row, text="Choose folder", command=self._browse_output)
        self.choose_output_button.grid(row=0, column=2, sticky="e")

        self.name_row = ttk.Frame(form, style="Card.TFrame")
        self.name_row.grid(row=4, column=0, sticky="ew", padx=20, pady=(2, 8))
        self.name_row.grid_columnconfigure(1, weight=1)
        ttk.Label(self.name_row, text="Output file name").grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.name_entry = ttk.Entry(self.name_row, textvariable=self.output_name)
        self.name_entry.grid(row=0, column=1, sticky="ew")
        if tool.output != "file":
            self.name_row.grid_remove()

        self.options_button = ttk.Button(form, text="More options", command=self._toggle_options)
        self.options_button.grid(row=5, column=0, sticky="w", padx=20, pady=(3, 0))
        self.options_frame = ttk.Frame(form, style="Card.TFrame")
        self.options_frame.grid(row=6, column=0, sticky="ew", padx=20)
        self.conversion_controls = []
        self._render_options(tool)

        self.run_button = ttk.Button(form, text="Convert Now", style="Primary.TButton", command=self._start_conversion)
        self.run_button.grid(row=7, column=0, sticky="ew", padx=20, pady=(12, 9))
        self.progress = ttk.Progressbar(form, mode="indeterminate")
        self.progress.grid(row=8, column=0, sticky="ew", padx=20, pady=(0, 7))
        status_row = ttk.Frame(form, style="Card.TFrame")
        status_row.grid(row=9, column=0, sticky="ew", padx=20, pady=(1, 15))
        status_row.grid_columnconfigure(0, weight=1)
        ttk.Label(status_row, textvariable=self.status, style="CardMuted.TLabel").grid(row=0, column=0, sticky="w")
        self.open_button = ttk.Button(status_row, text="Open Output Folder", command=self._open_output)
        self.open_button.grid(row=0, column=1, sticky="e")
        self.open_button.state(["disabled"])

        self.conversion_controls.extend([self.select_button, self.clear_button, self.choose_output_button, self.run_button, self.options_button])
        if tool.output == "file":
            self.conversion_controls.append(self.name_entry)
        self._update_input_list()

    def _card(self, parent: tk.Widget) -> tk.Frame:
        return tk.Frame(parent, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)

    def _bind_click(self, widget: tk.Widget, callback) -> None:
        if isinstance(widget, ttk.Button):
            return
        widget.bind("<Button-1>", lambda _event: callback())
        for child in widget.winfo_children():
            self._bind_click(child, callback)

    def _select_button_text(self, tool: Tool) -> str:
        if tool.multiple:
            return "＋  Select files"
        if tool.category == "Image Tools":
            return "＋  Select image"
        if tool.category == "Word Tools":
            return "＋  Select Word document"
        if tool.category == "Excel Tools":
            return "＋  Select Excel workbook"
        if tool.category == "PowerPoint Tools":
            return "＋  Select PowerPoint presentation"
        return "＋  Select PDF file"

    def _description(self, tool: Tool) -> str:
        special = {
            "pdf_to_ppt": "Each PDF page becomes a full-slide image, preserving the original page appearance.",
            "pdf_to_editable_ppt": "Text is rebuilt as editable text boxes. Complex layouts, scans and unusual fonts may need manual cleanup.",
            "pdf_to_word": "Text is extracted into editable paragraphs; the original layout and unusual fonts may not be retained.",
            "pdf_to_excel": "Detected tables and text are extracted. Scanned pages require OCR, which is not included.",
            "ppt_to_pdf": "Exports slide text and basic content locally. Detailed graphics and animations may look different.",
            "ppt_to_images": "Creates slide previews from text and basic shapes; this is not an Office-quality renderer.",
        }
        return special.get(tool.operation, TOOL_DESCRIPTIONS[tool.name])

    def _default_output_name(self, tool: Tool) -> str:
        if tool.operation == "merge_pdf":
            stem = "merged"
        elif tool.operation == "image_to_pdf":
            stem = "images"
        else:
            stem = self.inputs[0].stem if self.inputs else "output"
        if tool.operation in {"jpg_to_png", "png_to_jpg"}:
            return ""
        if tool.operation == "compress_image":
            stem = f"{stem}_compressed"
        if tool.operation == "resize_image":
            stem = f"{stem}_resized"
        if tool.operation == "compress_pdf":
            stem = f"{stem}_compressed"
        if tool.operation == "rotate_pdf":
            stem = f"{stem}_rotated"
        return f"{stem}{tool.extension}"

    def _render_options(self, tool: Tool) -> None:
        for child in self.options_frame.winfo_children():
            child.destroy()
        self.option_vars.clear()
        if not tool.options:
            self.options_button.grid_remove()
            self.options_frame.grid_remove()
            return
        self.options_button.grid()
        self.options_button.configure(text="More options")
        labels = {
            "password": "PDF password",
            "dpi": "Image quality (DPI)",
            "rotation": "Rotation (degrees)",
            "quality": "JPEG quality (1–95)",
            "width": "Maximum width (px)",
            "height": "Maximum height (px)",
        }
        defaults = {"dpi": "150", "rotation": "90", "quality": "75", "width": "1200", "height": "1200", "password": ""}
        for index, option in enumerate(tool.options):
            variable = tk.StringVar(value=defaults[option])
            self.option_vars[option] = variable
            row, column = divmod(index, 3)
            ttk.Label(self.options_frame, text=labels[option], style="CardMuted.TLabel").grid(row=row * 2, column=column, sticky="w", padx=(0, 18), pady=(6, 0))
            entry = ttk.Entry(self.options_frame, textvariable=variable, width=20, show="*" if option == "password" else "")
            entry.grid(row=row * 2 + 1, column=column, sticky="w", padx=(0, 18), pady=(2, 7))
            self.conversion_controls.append(entry)
        self.options_frame.grid_remove()

    def _toggle_options(self) -> None:
        self.advanced_expanded = not self.advanced_expanded
        if self.advanced_expanded:
            self.options_frame.grid()
            self.options_button.configure(text="Fewer options")
        else:
            self.options_frame.grid_remove()
            self.options_button.configure(text="More options")

    def _browse_inputs(self) -> None:
        tool = self.selected_tool
        if not tool:
            return
        filetypes = [("Supported files", " ".join(f"*{ext}" for ext in tool.extensions)), ("All files", "*.*")]
        if tool.multiple:
            chosen = filedialog.askopenfilenames(title="Select input files", filetypes=filetypes)
        else:
            one = filedialog.askopenfilename(title="Select input file", filetypes=filetypes)
            chosen = (one,) if one else ()
        for item in chosen:
            path = Path(item)
            if path not in self.inputs:
                self.inputs.append(path)
        if not tool.multiple and self.inputs:
            self.inputs[:] = self.inputs[-1:]
        self._update_input_list()
        self.output_name.set(self._default_output_name(tool))

    def _update_input_list(self) -> None:
        if not hasattr(self, "input_list"):
            return
        self.input_list.delete(0, "end")
        for path in self.inputs:
            self.input_list.insert("end", path.name)
        if hasattr(self, "input_summary"):
            if not self.inputs:
                summary = "No file selected"
            elif len(self.inputs) == 1:
                summary = f"Selected: {self.inputs[0].name}"
            else:
                summary = f"{len(self.inputs)} files selected"
            self.input_summary.configure(text=summary)

    def _clear_inputs(self) -> None:
        self.inputs.clear()
        self._update_input_list()
        if self.selected_tool:
            self.output_name.set(self._default_output_name(self.selected_tool))

    def _browse_output(self) -> None:
        chosen = filedialog.askdirectory(title="Choose output folder", initialdir=self.output_dir)
        if chosen:
            self.output_dir = Path(chosen)
            self.output_display.configure(text=str(self.output_dir))

    def _start_conversion(self) -> None:
        tool = self.selected_tool
        if not tool:
            return
        if not self.inputs:
            messagebox.showwarning(APP_NAME, "Select a file to continue.")
            return
        if not tool.multiple and len(self.inputs) > 1:
            self.inputs[:] = self.inputs[:1]
            self._update_input_list()
        if tool.output == "file":
            name = self.output_name.get().strip()
            if not name or Path(name).name != name or any(char in name for char in "\\/:") or Path(name).suffix.lower() != tool.extension:
                messagebox.showwarning(APP_NAME, f"Enter a file name ending in {tool.extension}, without a folder path.")
                return
        try:
            options = {name: variable.get().strip() for name, variable in self.option_vars.items()}
            for name in ("dpi", "quality", "width", "height", "rotation"):
                if name in options:
                    int(options[name])
            self.output_dir.mkdir(parents=True, exist_ok=True)
        except (ValueError, OSError) as exc:
            messagebox.showerror(APP_NAME, f"Check the output folder and numeric options.\n\n{exc}")
            return

        self.is_running = True
        self._set_conversion_controls(False)
        self.progress.start(12)
        self.status.set("Converting on this device…")
        threading.Thread(
            target=self._worker,
            args=(tool, tuple(self.inputs), options, self.output_dir, self.output_name.get().strip()),
            daemon=True,
        ).start()

    def _set_conversion_controls(self, enabled: bool) -> None:
        for widget in self.conversion_controls:
            if enabled:
                widget.state(["!disabled"])
            else:
                widget.state(["disabled"])

    def _worker(self, tool: Tool, sources: tuple[Path, ...], options: dict[str, str], output_dir: Path, output_name: str) -> None:
        try:
            result = self._convert(tool, list(sources), options, output_dir, output_name)
        except Exception as exc:
            self.root.after(0, lambda error=exc: self._conversion_failed(error))
            return
        self.root.after(0, lambda: self._conversion_succeeded(result, output_dir))

    def _convert(self, tool: Tool, sources: list[Path], options: dict[str, str], output_dir: Path, output_name: str):
        destination = output_dir / output_name
        password = options.get("password", "")
        operation = tool.operation
        if operation == "image_to_pdf":
            return [pdf_engine.image_to_pdf(sources, destination)]
        if operation in {"pdf_to_jpg", "pdf_to_png"}:
            return pdf_engine.pdf_to_images(sources[0], output_dir, operation.removeprefix("pdf_to_"), password=password, dpi=int(options.get("dpi", "150")))
        if operation == "pdf_to_ppt":
            return [pdf_engine.pdf_to_powerpoint(sources[0], destination, password=password, dpi=int(options.get("dpi", "150")))]
        if operation == "merge_pdf":
            return [pdf_engine.merge_pdfs(sources, destination, password=password)]
        if operation == "split_pdf":
            return pdf_engine.split_pdf(sources[0], output_dir, password=password)
        if operation == "compress_pdf":
            return [pdf_engine.compress_pdf(sources[0], destination, password=password)]
        if operation == "rotate_pdf":
            return [pdf_engine.rotate_pdf(sources[0], destination, int(options["rotation"]), password=password)]
        if operation == "pdf_to_word":
            return [pdf_engine.pdf_to_word(sources[0], destination, password=password)]
        if operation == "pdf_to_excel":
            return [pdf_engine.pdf_to_excel(sources[0], destination, password=password)]
        if operation == "pdf_to_editable_ppt":
            return [pdf_engine.pdf_to_editable_powerpoint(sources[0], destination, password=password)]
        if operation == "pdf_to_txt":
            return [pdf_engine.pdf_to_text(sources[0], destination, password=password)]
        if operation == "pdf_to_html":
            return [pdf_engine.pdf_to_html(sources[0], destination, password=password)]
        if operation == "compress_image":
            return [image_engine.compress_image(sources[0], destination, int(options["quality"]))]
        if operation == "resize_image":
            return [image_engine.resize_image(sources[0], destination, int(options["width"]), int(options["height"]), quality=int(options["quality"]))]
        if operation in {"jpg_to_png", "png_to_jpg"}:
            return image_engine.convert_images(sources, output_dir, output_format="png" if operation == "jpg_to_png" else "jpg")
        if operation == "word_to_pdf":
            return [word_engine.word_to_pdf(sources[0], destination)]
        if operation == "excel_to_pdf":
            return [excel_engine.excel_to_pdf(sources[0], destination)]
        if operation == "excel_to_csv":
            return [excel_engine.excel_to_csv(sources[0], destination)]
        if operation == "ppt_to_pdf":
            return [powerpoint_engine.powerpoint_to_pdf(sources[0], destination)]
        if operation == "ppt_to_images":
            return powerpoint_engine.powerpoint_to_images(sources[0], output_dir)
        raise ValueError(f"Unknown conversion: {operation}")

    def _conversion_failed(self, error: Exception) -> None:
        self.progress.stop()
        self.is_running = False
        self._set_conversion_controls(True)
        self.status.set(f"Conversion failed: {error}")
        messagebox.showerror(APP_NAME, f"Conversion failed.\n\n{error}")

    def _conversion_succeeded(self, result, output_dir: Path) -> None:
        self.progress.stop()
        self.is_running = False
        self._set_conversion_controls(True)
        count = len(result) if isinstance(result, list) else 1
        self.output_dir = output_dir
        self.output_display.configure(text=str(output_dir))
        self.status.set(f"Done. Created {count} file(s).")
        self.open_button.state(["!disabled"])
        messagebox.showinfo(APP_NAME, f"Conversion complete.\n\nCreated {count} output file(s).")

    def _open_output(self) -> None:
        if self.output_dir.exists():
            import os
            try:
                os.startfile(str(self.output_dir))
            except OSError as exc:
                messagebox.showerror(APP_NAME, f"Could not open the output folder.\n\n{exc}")


def main() -> None:
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()
