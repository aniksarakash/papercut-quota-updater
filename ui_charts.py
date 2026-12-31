"""The charts: bars are drawn with smooth edges as one picture, text and mouse handling are plain Tk."""
import tkinter as tk

import ui_theme as ui
from pdfium_tools import Picture
from ui_theme import CARD, LINE, MUTED, NAVY, TEXT, Tooltip

THICKEST = 22  # bars never fill their row, so a chart with few bars stays calm


def bar(picture, x0, y0, x1, y1, colour, end=None):
    """A bar that is round only at its data end: "right", "top", or None for a middle segment."""
    if x1 - x0 < .5 or y1 - y0 < .5:
        return
    if end:
        radius = min(4, (x1 - x0) / 2, (y1 - y0) / 2)
        picture.rect(x0, y0, x1, y1, colour, radius)
        x1, y0 = (x1 - radius, y0) if end == "right" else (x1, y0 + radius)
    picture.rect(x0, y0, x1, y1, colour)


def nice_step(highest):
    """A round distance between about four gridlines."""
    raw, size = max(highest, 1) / 4, 1
    while size * 10 <= raw:
        size *= 10
    return next(size * factor for factor in (1, 2, 2.5, 5, 10) if size * factor >= raw)


def short(value):
    if value >= 999_500:
        return f"{value / 1_000_000:.1f}M"
    return f"{value / 1000:.0f}K" if value >= 10_000 else f"{value:,.0f}"


class Chart(tk.Canvas):
    """Shared by all charts: title, empty message, growing bars, and an explanation under the mouse."""

    def __init__(self, parent, theme, height=150):
        super().__init__(parent, background=CARD, highlightthickness=0, height=theme.px(height), width=theme.px(200))
        self.theme, self.px, self.fonts = theme, theme.px, theme.fonts
        self.title = self.note = self.empty = ""
        self.marks, self.picture, self.timer, self.grown = [], None, None, 0.0
        self.bind("<Configure>", self.resized)
        self.bind("<Motion>", self.hover, add="+")
        self.bind("<Leave>", lambda _: self.delete("hover"), add="+")
        Tooltip(theme, self, self.tip).DELAY = 80

    def resized(self, _):
        if self.timer:
            self.timer()
        self.timer = ui.later(self, 40, lambda: self.winfo_exists() and self.render())

    def show(self):
        """Draw new data, letting the bars grow."""
        def step(part):
            self.grown = part
            self.render()
        ui.animate(self, 380, step)

    def render(self):
        self.timer = None
        width, height = self.winfo_width(), self.winfo_height()
        if width < 50 or height < 50:
            return
        self.delete("all")
        self.marks = []
        self.create_text(0, 0, text=self.title, anchor="nw", font=self.fonts["bold"], fill=NAVY)
        top = self.fonts["bold"].metrics("linespace")
        if self.has_data():
            if self.note:
                self.create_text(0, top, text=self.note, anchor="nw", font=self.fonts["small"], fill=MUTED)
                top += self.fonts["small"].metrics("linespace")
            shapes = []
            self.layout(width, height, top + self.px(6), shapes)

            picture = Picture(width, height)
            for shape in shapes:
                bar(picture, *shape)
            self.picture = tk.PhotoImage(master=self, data=picture.png())
            self.tag_lower(self.create_image(0, 0, image=self.picture, anchor="nw"))
            self.tag_lower("grid")
        else:
            self.create_text(width / 2, height / 2 + self.px(8), text=self.empty, width=width * .8, justify="center",
                             font=self.fonts["body"], fill=MUTED)

    def mark_at(self, event):
        return next((mark for mark in self.marks if mark[0] <= event.x <= mark[2] and mark[1] <= event.y <= mark[3]), None)

    def tip(self, event):
        mark = self.mark_at(event)
        return mark[4] if mark else ""

    def hover(self, event):
        self.delete("hover")
        mark = self.mark_at(event)
        if mark:
            self.create_rectangle(*mark[:4], fill="#EAF0FB", width=0, tags="hover")
            self.tag_lower("hover")

    def cut(self, text, room, font):
        """Shorten a label that does not fit."""
        if font.measure(text) <= room:
            return text
        while text and font.measure(text + "…") > room:
            text = text[:-1]
        return text + "…"


class BarList(Chart):
    """Horizontal bars with the name on the left and the value at the end. `rows`: (name, value, explanation)."""

    def __init__(self, parent, theme, colour, height=150, form="{:,.0f}"):
        self.rows, self.colour, self.form = [], colour, form
        super().__init__(parent, theme, height)

    def has_data(self):
        return any(value for _, value, _ in self.rows)

    def layout(self, width, height, top, shapes):
        font, px = self.fonts["small"], self.px
        row = min((height - top) / len(self.rows), px(34))
        names = min(max(font.measure(name) for name, _, _ in self.rows), width * .36)
        values = max(font.measure(self.form.format(value)) for _, value, _ in self.rows)
        left, room = names + px(8), width - names - values - px(18)
        highest = max(value for _, value, _ in self.rows)
        thick = min(row * .62, px(THICKEST))
        self.create_line(left, top, left, top + row * len(self.rows), fill=LINE, tags="grid")
        for index, (name, value, tip) in enumerate(self.rows):
            y = top + row * (index + .5)
            end = left + max(room * value / highest * self.grown, px(2) if value else 0)
            shapes.append((left, y - thick / 2, end, y + thick / 2, self.colour, "right"))
            self.create_text(names, y, text=self.cut(name, names, font), anchor="e", font=font, fill=TEXT)
            self.create_text(end + px(6), y, text=self.form.format(value), anchor="w", font=font, fill=TEXT)
            self.marks.append((0, y - row / 2, width, y + row / 2, tip))


class Columns(Chart):
    """One stacked column per month. `rows`: (label, [value per series], explanation)."""

    def __init__(self, parent, theme, series, height=150):
        self.rows, self.series = [], series  # series: (name, colour)
        super().__init__(parent, theme, height)

    def has_data(self):
        return bool(self.rows)

    def layout(self, width, height, top, shapes):
        font, px = self.fonts["small"], self.px
        line = font.metrics("linespace")
        x = 0
        for name, colour in self.series:
            shapes.append((x, top + line / 2 - px(5), x + px(10), top + line / 2 + px(5), colour, None))
            self.create_text(x + px(15), top, text=name, anchor="nw", font=font, fill=TEXT)
            x += px(33) + font.measure(name)
        top += line + px(4) + line  # legend, then room for the total above the highest column
        bottom = height - 2 * line - px(4)

        rows = self.rows[-max(1, int((width - px(50)) // px(78))):]  # the latest months that fit
        highest = max(sum(values) for _, values, _ in rows)
        step = nice_step(highest)
        ticks = [step * index for index in range(int(-(-highest // step)) + 1)]
        left = max(font.measure(short(tick)) for tick in ticks) + px(8)

        def place(value):
            return bottom - (bottom - top) * value / ticks[-1]
        for tick in ticks:
            self.create_line(left, place(tick), width, place(tick), fill=LINE, tags="grid")
            self.create_text(left - px(6), place(tick), text=short(tick), anchor="e", font=font, fill=MUTED)

        slot = min((width - left) / len(rows), px(130))
        half = min(slot * .5, px(THICKEST + 2)) / 2
        for index, (label, values, tip) in enumerate(rows):
            middle, base, total = left + slot * (index + .5), bottom, sum(values)
            last = max(i for i, value in enumerate(values) if value) if total else 0
            for i, value in enumerate(values):
                tall = (bottom - top) * value / ticks[-1] * self.grown
                if value:
                    tall = max(tall, px(3))
                    shapes.append((middle - half, base - tall, middle + half, base, self.series[i][1],
                                   "top" if i == last else None))
                    base -= tall + 2  # a thin gap separates the parts
            total_label = self.create_text(middle, base - px(2), text=short(total), anchor="s", font=font, fill=TEXT)
            behind = self.create_rectangle(*self.bbox(total_label), fill=CARD, width=0)  # hides the gridline there
            self.tag_lower(behind, total_label)
            self.create_text(middle, bottom + px(4), text=label, anchor="n", justify="center", font=font, fill=TEXT)
            self.marks.append((middle - slot / 2, top - line, middle + slot / 2, height, tip))
