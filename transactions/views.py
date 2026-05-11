from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction as db_transaction
from django.db.models import Q
from django.shortcuts import render, redirect

from accounts.models import CustomerProfile
from .forms import DepositForm, WithdrawForm, TransferForm
from .models import Transaction


@login_required
def buy_service_view(request):
    profile = request.user.profile

    # Simple fixed pricing catalog
    DEBIT_CARD_PRICES = {
        "1": 10.00,
        "2": 20.00,
        "3": 35.00,
    }
    CHECKBOOK_PRICES = {
        "20": 5.00,
        "50": 12.00,
        "100": 20.00,
    }

    if request.method != "POST":
        return redirect("dashboard")

    service_type = request.POST.get("service_type")
    if service_type not in ("debit_card", "checkbook"):
        messages.error(request, "Invalid service selection.")
        return redirect("dashboard")

    debit_card_page = request.POST.get("debit_card_page")
    checkbook_size = request.POST.get("checkbook_size")

    try:
        if service_type == "debit_card":
            if debit_card_page not in DEBIT_CARD_PRICES:
                raise ValueError("Invalid debit card page")
            price = DEBIT_CARD_PRICES[debit_card_page]
            service_label = f"Debit Card (Page {debit_card_page}) - Worldwide"
        else:
            if checkbook_size not in CHECKBOOK_PRICES:
                raise ValueError("Invalid checkbook size")
            price = CHECKBOOK_PRICES[checkbook_size]
            service_label = f"Checkbook ({checkbook_size} checks)"
    except ValueError:
        messages.error(request, "Please select a valid option.")
        return redirect("dashboard")

    from decimal import Decimal

    price_decimal = Decimal(str(price))

    if price_decimal <= 0:
        messages.error(request, "Invalid price.")
        return redirect("dashboard")

    # Lock profile and deduct balance safely
    with db_transaction.atomic():
        profile_locked = CustomerProfile.objects.select_for_update().get(pk=profile.pk)
        if price_decimal > profile_locked.balance:
            messages.error(request, "Insufficient funds to complete this purchase.")
            return redirect("dashboard")

        profile_locked.balance -= price_decimal
        profile_locked.save(update_fields=["balance"])

        Transaction.objects.create(
            transaction_type="WITHDRAWAL",
            amount=price_decimal,
            sender=profile_locked,
            description=f"Purchase: {service_label}",
        )

    messages.success(request, f"Purchase successful! Paid ${price_decimal:.2f} for {service_label}.")
    return redirect("dashboard")


@login_required
def deposit_view(request):

    profile = request.user.profile

    if request.method == "POST":
        form = DepositForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            description = form.cleaned_data.get("description", "")

            if amount <= 0:
                messages.error(request, "Amount must be greater than 0.")
                return render(request, "transactions/deposit.html", {"form": form})

            with db_transaction.atomic():
                profile_locked = CustomerProfile.objects.select_for_update().get(pk=profile.pk)
                profile_locked.balance += amount
                profile_locked.save(update_fields=["balance"])

                Transaction.objects.create(
                    transaction_type="DEPOSIT",
                    amount=amount,
                    receiver=profile_locked,
                    description=description or f"Deposit of {amount}",
                )

            messages.success(request, f"Successfully deposited ${amount:.2f}")
            return redirect("dashboard")
    else:
        form = DepositForm()

    return render(request, "transactions/deposit.html", {"form": form})


@login_required
def withdraw_view(request):
    profile = request.user.profile

    if request.method == "POST":
        form = WithdrawForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            description = form.cleaned_data.get("description", "")

            if amount <= 0:
                messages.error(request, "Amount must be greater than 0.")
                return render(
                    request,
                    "transactions/withdraw.html",
                    {"form": form, "balance": profile.balance},
                )

            if amount > profile.balance:
                messages.error(request, "Insufficient funds.")
            else:
                with db_transaction.atomic():
                    profile_locked = CustomerProfile.objects.select_for_update().get(pk=profile.pk)
                    profile_locked.balance -= amount
                    profile_locked.save(update_fields=["balance"])

                    Transaction.objects.create(
                        transaction_type="WITHDRAWAL",
                        amount=amount,
                        sender=profile_locked,
                        description=description or f"Withdrawal of {amount}",
                    )

                messages.success(request, f"Successfully withdrew ${amount:.2f}")
                return redirect("dashboard")
    else:
        form = WithdrawForm()

    return render(
        request,
        "transactions/withdraw.html",
        {"form": form, "balance": profile.balance},
    )


@login_required
def transfer_view(request):
    profile = request.user.profile

    if request.method == "POST":
        form = TransferForm(request.POST)
        if form.is_valid():
            account_number = form.cleaned_data["account_number"]
            amount = form.cleaned_data["amount"]
            description = form.cleaned_data.get("description", "")

            if amount <= 0:
                messages.error(request, "Amount must be greater than 0.")
            elif amount > profile.balance:
                messages.error(request, "Insufficient funds.")
            elif account_number == profile.account_number:
                messages.error(request, "Cannot transfer to your own account.")
            else:
                try:
                    receiver = CustomerProfile.objects.get(account_number=account_number)
                except CustomerProfile.DoesNotExist:
                    messages.error(request, "Recipient account not found.")
                    return render(
                        request,
                        "transactions/transfer.html",
                        {"form": form, "balance": profile.balance},
                    )

                with db_transaction.atomic():
                    # Lock both accounts to prevent race-condition inconsistencies.
                    profile_locked = CustomerProfile.objects.select_for_update().get(pk=profile.pk)
                    receiver_locked = CustomerProfile.objects.select_for_update().get(pk=receiver.pk)

                    if amount > profile_locked.balance:
                        messages.error(request, "Insufficient funds.")
                        return render(
                            request,
                            "transactions/transfer.html",
                            {"form": form, "balance": profile_locked.balance},
                        )

                    profile_locked.balance -= amount
                    profile_locked.save(update_fields=["balance"])

                    receiver_locked.balance += amount
                    receiver_locked.save(update_fields=["balance"])

                    Transaction.objects.create(
                        transaction_type="TRANSFER",
                        amount=amount,
                        sender=profile_locked,
                        receiver=receiver_locked,
                        description=description or f"Transfer to {receiver_locked.account_number}",
                    )

                messages.success(
                    request,
                    f"Successfully transferred ${amount:.2f} to {receiver.user.get_full_name()}",
                )
                return redirect("dashboard")
    else:
        form = TransferForm()

    return render(
        request,
        "transactions/transfer.html",
        {"form": form, "balance": profile.balance},
    )


@login_required
def transaction_history_view(request):
    profile = request.user.profile

    transactions_list = Transaction.objects.filter(Q(sender=profile) | Q(receiver=profile))

    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    return render(request, "transactions/history.html", {"transactions": transactions})

