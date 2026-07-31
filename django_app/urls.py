from django.urls import path

from django_app import views


urlpatterns = [
    path("", views.portfolio_home, name="portfolio_home"),
    path("display/", views.show_result, name="show_result"),
    path("ai-question/", views.ask_ai_question, name="ask_ai_question"),
]
