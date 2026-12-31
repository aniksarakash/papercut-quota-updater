"""Colours, fonts, drawn images, button styles, tooltips and animations."""
import ctypes
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from pdfium_tools import Picture

NAVY, NAVY_LIGHT = "#12294B", "#24426F"
PAGE, CARD, LINE = "#EEF2F9", "#FFFFFF", "#D5DDEA"
TEXT, MUTED = "#1B2A41", "#55657E"
GREEN, BLUE, AMBER, RED, PURPLE = "#0B7A4B", "#1F5FD0", "#B45F06", "#C0322B", "#6B3FC4"
TINT = {GREEN: "#E3F5EC", BLUE: "#E6EFFD", AMBER: "#FFF3D6", RED: "#FDE8E6", PURPLE: "#EFE8FC", NAVY: "#E7ECF5"}
STRIPE = "#F7F9FD"

FONT_FAMILY = {"en": "Segoe UI", "bn": "Nirmala UI"}
FONTS = {"body": (10, "normal"), "bold": (10, "bold"), "small": (9, "normal"), "heading": (12, "bold"),
         "title": (16, "bold"), "number": (17, "bold")}


# ---------------------------------------------------------------- Drawing

def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))


def mix(colour, other, amount):
    return "#" + "".join(f"{round(255 * (a + (b - a) * amount)):02X}" for a, b in zip(rgb(colour), rgb(other)))


def paint_symbol(symbol, colour, size):
    """A filled circle holding a white symbol."""
    picture, unit = Picture(size, size), size / 16
    picture.circle(8 * unit, 8 * unit, 7.5 * unit, colour)
    if symbol == "check":
        picture.lines([(x * unit, y * unit) for x, y in ((4.6, 8.3), (7, 10.7), (11.4, 5.7))], "#FFFFFF", 1.7 * unit)
    else:  # "!", "?", "i" or a step number
        picture.letter(symbol, 8 * unit, 12 * unit, 11 * unit, "#FFFFFF")
    return picture


def paint_tick_box(ticked):
    picture = Picture(16, 16)
    picture.rect(1, 1, 15, 15, GREEN if ticked else CARD, 3.5, GREEN if ticked else "#8FA3C0")
    if ticked:
        picture.lines([(4.4, 8.3), (7, 10.9), (11.7, 5.3)], "#FFFFFF", 1.8)
    return picture


def paint_logo():
    """A printer on a green tile, 64 x 64."""
    picture = Picture(64, 64)
    picture.rect(1, 1, 63, 63, "#16A66A", 15)
    picture.rect(20, 11, 44, 30, "#FFFFFF", 2)
    picture.rect(11, 24, 53, 45, NAVY, 6)
    picture.circle(46, 31, 2.2, "#FFC845")
    picture.rect(19, 37, 45, 54, "#FFFFFF", 2)
    for y in (43, 48):
        picture.lines([(24, y), (40, y)], "#16A66A", 2)
    return picture


# ---------------------------------------------------------------- Animation

def _animations_wanted():
    """Follow the Windows setting "Animation effects"."""
    wanted = ctypes.c_int(1)
    try:
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(wanted), 0)
    except (AttributeError, OSError):
        pass
    return bool(wanted.value)


ANIMATE = _animations_wanted()


def later(widget, milliseconds, action):
    """Call action() after a while. Returns a function that cancels it.

    The timer belongs to the main window. Tk keeps the timer of a closed widget but gives its name away, so the timer
    would then call a function of some other widget.
    """
    root = widget.nametowidget(".")
    timer = root.after(milliseconds, action)
    return lambda: root.after_cancel(timer)


def animate(widget, milliseconds, step, done=None):
    """Call step(0..1) smoothly until the time is up. A newer call for the same step replaces it."""
    start = time.perf_counter()

    def tick():
        if not widget.winfo_exists():
            return
        part = min(1.0, (time.perf_counter() - start) * 1000 / milliseconds) if ANIMATE else 1.0
        step(1 - (1 - part) ** 3)
        if part < 1:
            later(widget, 15, tick)
        elif done:
            done()
    tick()


def fade_in(window, milliseconds=140):
    animate(window, milliseconds, lambda part: window.attributes("-alpha", part))


def shake(window):
    """A short side-to-side movement for errors."""
    x, y = window.winfo_x(), window.winfo_y()
    offsets = (-9, 9, -6, 6, -3, 3, 0)
    animate(window, 320, lambda part: window.geometry(
        f"+{x + (offsets[min(int(part * len(offsets)), len(offsets) - 1)] if ANIMATE else 0)}+{y}"))


# ---------------------------------------------------------------- Theme

class Theme:
    def __init__(self, root, language):
        self.root = root
        self.scale = root.winfo_fpixels("1i") / 96
        self.images = {}
        self.fonts = {name: tkfont.Font(root, size=size, weight=weight) for name, (size, weight) in FONTS.items()}
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self._styles()
        self.set_language(language)
        root.configure(background=PAGE)
        for key in ("<Tab>", "<Shift-Tab>"):
            root.bind_all(key, lambda _: setattr(Tooltip, "last_tab", time.perf_counter()), add="+")
        root.iconphoto(True, self.logo(64), self.logo(32))

    def px(self, value):
        return round(value * self.scale)

    def set_language(self, language):
        available = tkfont.families(self.root)
        family = FONT_FAMILY[language] if FONT_FAMILY[language] in available else "Segoe UI"
        for font in self.fonts.values():
            font.configure(family=family)
        self.style.configure("Treeview", rowheight=self.fonts["body"].metrics("linespace") + self.px(9))

    def image(self, key, make, zoom=None, clip=None):
        if key not in self.images:
            self.images[key] = tk.PhotoImage(master=self.root, data=make().png(zoom or self.scale, clip))
        return self.images[key]

    def logo(self, size):
        return self.image(("logo", size), paint_logo, size * self.scale / 64)

    def symbol(self, symbol, colour, size=16):
        return self.image((symbol, colour, size), lambda: paint_symbol(symbol, colour, size))

    def tick_box(self, ticked):
        return self.image(("tick box", ticked), lambda: paint_tick_box(ticked))

    def face(self, fill, line):
        """A rounded button. It is drawn large because Tk repeats the middle to fill the button."""
        def make():
            picture = Picture(240, 48)
            picture.rect(.5, .5, 239.5, 47.5, fill, 7, line)
            return picture
        return self.image(("face", fill, line), make)

    def corners(self, fill, line, behind):
        """The four corner pieces of a rounded panel."""
        def make():
            picture = Picture(40, 40)
            picture.rect(0, 0, 40, 40, behind)
            picture.rect(.5, .5, 39.5, 39.5, fill, 8, line)
            return picture
        return [self.image(("corner", fill, line, behind, x, y), make, clip=(x, y, x + 9, y + 9))
                for x in (0, 31) for y in (0, 31)]

    def _styles(self):
        style, px = self.style, self.px
        style.configure(".", background=PAGE, foreground=TEXT, font=self.fonts["body"])

        buttons = {  # name: (fill, outline, text)
            "Primary": (GREEN, GREEN, "#FFFFFF"), "Blue": (BLUE, BLUE, "#FFFFFF"),
            "Plain": (CARD, "#B9C5D8", TEXT), "Header": (NAVY, "#4A6695", "#D7E1F2"),
            "HeaderOn": ("#FFFFFF", "#FFFFFF", NAVY),
        }
        for name, (fill, line, text) in buttons.items():
            towards = "#000000" if name in ("Primary", "Blue") else BLUE
            style.element_create(
                f"{name}.face", "image", self.face(fill, line),
                ("disabled", self.face("#E3E8F0", "#E3E8F0")), ("pressed", self.face(mix(fill, towards, .25), line)),
                ("active", self.face(mix(fill, towards, .12), line)),
                ("focus", self.face(fill, "#FFB020" if fill != CARD else BLUE)), border=px(9), padding=0, width=px(20),
                height=px(20), sticky="nsew")
            style.layout(f"{name}.TButton", [(f"{name}.face", {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
            style.configure(f"{name}.TButton", padding=(px(16), px(7)), foreground=text, anchor="center",
                            background=NAVY if name.startswith("Header") else CARD,
                            font=self.fonts["body" if name == "Plain" else "bold"])
            style.map(f"{name}.TButton", foreground=[("disabled", "#6E7C92")],
                      background=[("active", NAVY if name.startswith("Header") else CARD)])
        for name in ("Header", "HeaderOn"):
            style.configure(f"{name}.TButton", padding=(px(14), px(5)), width=0)  # as narrow as the text

        for colour, tint in TINT.items():
            for name in ("Primary", "Plain", "Blue"):
                style.configure(f"On{colour[1:]}.{name}.TButton", background=tint)
                style.map(f"On{colour[1:]}.{name}.TButton", background=[("active", tint)])

        for name in ("TEntry", "TCombobox"):
            style.configure(name, fieldbackground=CARD, foreground=TEXT, bordercolor="#B9C5D8", lightcolor=CARD,
                            darkcolor=CARD, padding=px(5), selectbackground=BLUE, selectforeground=CARD)
            style.map(name, bordercolor=[("focus", BLUE), ("active", "#8FA3C0")], lightcolor=[("focus", "#A9C5F7")],
                      fieldbackground=[("readonly", CARD)], foreground=[("readonly", TEXT)],
                      selectbackground=[("readonly", CARD)], selectforeground=[("readonly", TEXT)])
        style.configure("TCombobox", arrowcolor=BLUE, background=CARD, arrowsize=px(14))
        style.map("TCombobox", background=[("active", TINT[BLUE])])
        for option, value in (("background", CARD), ("foreground", TEXT), ("selectBackground", BLUE),
                              ("selectForeground", CARD), ("font", self.fonts["body"])):
            self.root.option_add(f"*TCombobox*Listbox.{option}", value)

        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nsew"})])
        style.layout("Treeview.Item", [("Treeitem.padding", {"sticky": "nsew", "children": [
            ("Treeitem.image", {"side": "left", "sticky": ""}), ("Treeitem.text", {"side": "left", "sticky": ""})]})])
        style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Item", padding=(px(8), 0, 0, 0))
        style.map("Treeview", background=[("selected", "#CFE0FC")], foreground=[("selected", NAVY)])
        style.configure("Treeview.Heading", background=NAVY, foreground=CARD, relief="flat", borderwidth=0,
                        font=self.fonts["bold"], padding=(px(4), px(6)))
        style.map("Treeview.Heading", background=[("active", NAVY_LIGHT)])
        style.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nsew"})]})])
        style.configure("TScrollbar", background="#B4C1D6", troughcolor=PAGE, bordercolor=PAGE, lightcolor="#B4C1D6",
                        darkcolor="#B4C1D6", arrowsize=px(12))
        style.map("TScrollbar", background=[("disabled", PAGE), ("active", "#8597B4")],
                  lightcolor=[("disabled", PAGE)], darkcolor=[("disabled", PAGE)])


# ---------------------------------------------------------------- Widgets

class Panel(tk.Frame):
    """A rounded box. Only the corners are images, so it redraws quickly while a window is resized."""

    def __init__(self, parent, theme, fill=CARD, line=LINE, behind=PAGE, bar=None, padding=(12, 8)):
        super().__init__(parent, highlightthickness=1, padx=theme.px(padding[0]), pady=theme.px(padding[1]))
        self.theme, self.behind = theme, behind
        self.edges = [tk.Label(self, borderwidth=0, padx=0, pady=0) for _ in range(4)]
        for edge, (x, y) in zip(self.edges, ((0, 0), (0, 1), (1, 0), (1, 1))):
            edge.place(relx=x, rely=y, anchor=("s" if y else "n") + ("e" if x else "w"), bordermode="outside")
        if bar:
            tk.Frame(self, background=bar, width=theme.px(3)).place(
                x=theme.px(5), rely=.22, relheight=.56, bordermode="outside")
        self.paint(fill, line)

    def paint(self, fill, line):
        self.configure(background=fill, highlightbackground=line, highlightcolor=line)
        for edge, image in zip(self.edges, self.theme.corners(fill, line, self.behind)):
            edge.configure(image=image, background=fill)


class Tooltip:
    """Explains a widget when the mouse rests on it or the keyboard reaches it.

    `text` is a string, or a function that receives the mouse event and returns a string.
    """
    DELAY, STAY = 450, 12000
    last_tab = 0.0  # when the Tab key was last used
    current = None  # only one tooltip is open at a time

    def __init__(self, theme, widgets, text):
        self.theme, self.text = theme, text
        self.window = self.timer = self.shown = None
        for widget in widgets if isinstance(widgets, (list, tuple)) else [widgets]:
            widget.bind("<Enter>", self.wait, add="+")
            for event in ("<Leave>", "<ButtonPress>", "<KeyPress>", "<Destroy>", "<FocusOut>"):
                widget.bind(event, self.hide, add="+")
            widget.bind(*(("<Motion>", self.moved) if callable(text) else ("<FocusIn>", self.wait)), add="+")

    def wait(self, event):
        self.hide()
        if str(event.type) == "FocusIn" and time.perf_counter() - Tooltip.last_tab > .3:
            return  # focus came from a click or from the program, not the keyboard
        self.shown = self.text(event) if callable(self.text) else self.text
        if self.shown:
            self.timer = later(event.widget, self.DELAY, lambda: self.show(event.widget, self.shown))

    def moved(self, event):
        if self.text(event) != self.shown:
            self.wait(event)

    def hide(self, _=None):
        if Tooltip.current is self:
            Tooltip.current = None
        try:
            if self.timer:
                self.timer()
            if self.window:
                self.window.destroy()
        except tk.TclError:
            pass  # the widget is already gone
        self.window = self.timer = self.shown = None

    def show(self, widget, text):
        px = self.theme.px
        self.timer = None
        if Tooltip.current:
            Tooltip.current.hide()
        Tooltip.current = self
        self.window = window = tk.Toplevel(widget, background="#4A6695")
        window.withdraw()
        window.overrideredirect(True)
        window.attributes("-topmost", True, "-alpha", 0)
        tk.Label(window, text=text, font=self.theme.fonts["small"], background=NAVY, foreground=CARD,
                 justify="left", wraplength=px(320), padx=px(10), pady=px(7)).pack(padx=1, pady=1)
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        x, y = widget.winfo_pointerxy()
        if widget.winfo_containing(x, y) == widget:
            x, below, above = x + px(12), y + px(20), y - px(6)
        else:  # reached with the keyboard
            x, above = widget.winfo_rootx(), widget.winfo_rooty() - px(4)
            below = widget.winfo_rooty() + widget.winfo_height() + px(4)
        left, top = widget.winfo_vrootx(), widget.winfo_vrooty()
        right, bottom = left + widget.winfo_vrootwidth(), top + widget.winfo_vrootheight()
        y = below if below + height <= bottom else above - height
        window.geometry(f"+{max(left, min(x, right - width))}+{max(top, y)}")
        window.deiconify()
        fade_in(window, 120)
        self.timer = later(widget, self.STAY, self.hide)


class Progress(tk.Canvas):
    """A thin moving bar shown while files are being read."""

    def __init__(self, parent, theme):
        super().__init__(parent, height=theme.px(4), background=NAVY, highlightthickness=0)
        self.running = False

    def start(self):
        self.running = True
        self.move()

    def stop(self):
        self.running = False
        self.delete("all")

    def move(self):
        if self.running and self.winfo_exists():
            width, height = self.winfo_width(), self.winfo_height()
            part = (time.perf_counter() % 1.3) / 1.3 if ANIMATE else .5
            left = (part * 1.4 - .4) * width
            self.delete("all")
            for index, colour in enumerate(("#16A66A", "#FFC845", "#5B9BFF")):
                third = width * .4 / 3
                self.create_rectangle(left + index * third, 0, left + (index + 1) * third, height, fill=colour, width=0)
            later(self, 15, self.move)


class Toast:
    """A short message that slides up at the bottom of the window and leaves by itself."""

    def __init__(self, theme, parent):
        self.theme, self.parent, self.box = theme, parent, None

    def show(self, text, colour=GREEN, symbol="check"):
        if self.box and self.box.winfo_exists():
            self.box.destroy()
        px = self.theme.px
        self.box = box = tk.Label(
            self.parent, text="  " + text, image=self.theme.symbol(symbol, mix(colour, "#000000", .3), 20),
            compound="left", font=self.theme.fonts["bold"], background=colour, foreground=CARD, padx=px(16), pady=px(10))
        height = box.winfo_reqheight()

        def slide(part):
            box.place(relx=.5, rely=1, y=height - (height + px(66)) * part, anchor="s")

        def leave():
            if box.winfo_exists():
                animate(box, 220, lambda part: slide(1 - part), box.destroy)
        animate(box, 260, slide, lambda: later(box, 2600, leave))
        box.lift()


def wrap(label):
    """Keep a label's text wrapped to the width it is given."""
    label.bind("<Configure>", lambda event: label.configure(wraplength=max(event.width, 60)), add="+")
    return label
