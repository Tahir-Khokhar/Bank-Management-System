from django import forms
from decimal import Decimal


class DepositForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    description = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-input"
            field.widget.attrs["placeholder"] = (
                field.label or field_name.replace("_", " ").title()
            )


class WithdrawForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    description = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-input"
            field.widget.attrs["placeholder"] = (
                field.label or field_name.replace("_", " ").title()
            )


class TransferForm(forms.Form):
    account_number = forms.CharField(max_length=12, min_length=12)
    amount = forms.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    description = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-input"
            field.widget.attrs["placeholder"] = (
                field.label or field_name.replace("_", " ").title()
            )
