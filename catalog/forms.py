from django import forms
from django.core.files.uploadedfile import UploadedFile

from catalog.models import Product


FORBIDDEN_WORDS = (
    "казино",
    "криптовалюта",
    "крипта",
    "биржа",
    "дешево",
    "бесплатно",
    "обман",
    "полиция",
    "радар",
)

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_IMAGE_TYPES = (
    "image/jpeg",
    "image/png",
)


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = (
            "name",
            "description",
            "image",
            "category",
            "price",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            widget = field.widget

            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "form-check-input"
            else:
                widget.attrs["class"] = "form-control"

    def clean_name(self):
        name = self.cleaned_data.get("name", "")

        for word in FORBIDDEN_WORDS:
            if word in name.lower():
                raise forms.ValidationError(
                    f"Название не должно содержать запрещённое слово: {word}."
                )

        return name

    def clean_description(self):
        description = self.cleaned_data.get("description", "")

        for word in FORBIDDEN_WORDS:
            if word in description.lower():
                raise forms.ValidationError(
                    f"Описание не должно содержать запрещённое слово: {word}."
                )

        return description

    def clean_price(self):
        price = self.cleaned_data.get("price")

        if price is not None and price < 0:
            raise forms.ValidationError(
                "Цена не может быть отрицательной. Укажите положительное число."
            )

        return price

    def clean_image(self):
        image = self.cleaned_data.get("image")

        if not image:
            return image

        if not isinstance(image, UploadedFile):
            return image

        if image.size > MAX_IMAGE_SIZE:
            raise forms.ValidationError(
                "Размер изображения не должен превышать 5 МБ."
            )

        if image.content_type not in ALLOWED_IMAGE_TYPES:
            raise forms.ValidationError(
                "Разрешены только изображения в формате JPEG или PNG."
            )

        return image
