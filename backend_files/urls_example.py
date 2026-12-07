from django.urls import path

from .views import BiteCheckView, ChatView, ScanCardView

urlpatterns = [
    path("api/chat/", ChatView.as_view()),
    path("api/pep/scan/", ScanCardView.as_view()),
    path("api/bite/check/", BiteCheckView.as_view()),
]
