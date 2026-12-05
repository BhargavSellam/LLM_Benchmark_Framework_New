from django.urls import path
from django.views.generic import RedirectView
from .local_views import local_evaluation, local_export
from .views import dashboard, live_compare, evaluation_details, methodology

from .research_views import experiments, research, export, history

app_name = "benchmark"
urlpatterns = [
    path("local/", local_evaluation, name="local_evaluation"),
    path("local/export/", local_export, name="local_export"),
    path("", live_compare, name="live_compare"),
    path("methodology/", methodology, name="methodology"),
    path("evaluation-details/", evaluation_details, name="evaluation_details"),
    path("dashboard/", research, name="dashboard"),
    path("history/", RedirectView.as_view(pattern_name="benchmark:dashboard"), name="history"),
    path("experiments/", RedirectView.as_view(url="/dashboard/?mode=batch"), name="experiments"),
    path("research/<int:pk>/", research, name="research"),
    path("research/<int:pk>/export/<str:fmt>/", export, name="export"),
]
