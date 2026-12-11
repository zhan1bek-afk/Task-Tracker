"""Общие элементы форм."""

from django import forms


class StyledFormMixin:
    """Добавляет CSS-классы ко всем виджетам формы."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = "checkbox" if isinstance(widget, forms.CheckboxInput) else "input"
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {css}".strip()
