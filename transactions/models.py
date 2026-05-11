from django.db import models
from accounts.models import CustomerProfile
from django.core.validators import MinValueValidator
from decimal import Decimal

class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ("DEPOSIT", "Deposit"),
        ("WITHDRAWAL", "Withdrawal"),
        ("TRANSFER", "Transfer"),
    ]

    transaction_type = models.CharField(max_length=12, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2,validators=[MinValueValidator(Decimal(0.01))])

    class Meta:
        ordering = ["-timestamp"]

    sender = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name="sent_transactions",
        null=True,
        blank=True,
    )
    receiver = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name="received_transactions",
        null=True,
        blank=True,
    )
    description = models.CharField(max_length=255, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.transaction_type == "DEPOSIT":
            if self.sender is not None or self.receiver is None:
                raise ValidationError("Deposit must have receiver and no sender.")
        elif self.transaction_type == "WITHDRAWAL":
            if self.receiver is not None or self.sender is None:
                raise ValidationError("Withdrawal must have sender and no receiver.")
        elif self.transaction_type == "TRANSFER":
            if self.sender is None or self.receiver is None:
                raise ValidationError("Transfer must have both sender and receiver.")
            if self.sender_id == self.receiver_id:
                raise ValidationError("Transfer sender and receiver cannot be the same.")

        super().clean()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.transaction_type} - {self.amount} - {self.timestamp:%Y-%m-%d %H:%M}"
        )
