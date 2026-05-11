from django.urls import path
from . import views

urlpatterns = [
    path("deposit/", views.deposit_view, name="deposit"),
    path("withdraw/", views.withdraw_view, name="withdraw"),
    path("transfer/", views.transfer_view, name="transfer"),
    path("history/", views.transaction_history_view, name="transaction_history"),
    path("buy-service/", views.buy_service_view, name="buy_service"),
]

