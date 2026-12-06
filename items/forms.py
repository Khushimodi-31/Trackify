
from django import forms
from .models import Item, ItemRequest


class ItemForm(forms.ModelForm):

    class Meta:
        model = Item

        fields = [
            'title',
            'description',
            'item_type',
            'category',
            'colour',
            'location',
            'date',
            'image',
        ]

        widgets = {
            'date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'description': forms.Textarea(
                attrs={'rows': 4}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({
                    'class': 'form-select'
                })
            else:
                field.widget.attrs.update({
                    'class': 'form-control'
                })


class ItemRequestForm(forms.ModelForm):

    class Meta:
        model = ItemRequest

        fields = [
            'message',
            'attachment',
        ]

        widgets = {
            'message': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Why are you requesting this item?'
                }
            ),
            'attachment': forms.ClearableFileInput(
                attrs={
                    'accept': 'image/*,.pdf,.doc,.docx'
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if not isinstance(field.widget, forms.ClearableFileInput):
                field.widget.attrs.update({
                    'class': 'form-control'
                })
