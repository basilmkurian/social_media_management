from django.urls import path

from apps.scheduler.views import (
    ScheduleCalendarView,
    ScheduleDetailView,
    ScheduleListCreateView,
    ScheduleRetryView,
)

urlpatterns = [
    path('', ScheduleListCreateView.as_view(), name='schedule-list-create'),
    path('calendar/', ScheduleCalendarView.as_view(), name='schedule-calendar'),
    path('<uuid:schedule_id>/', ScheduleDetailView.as_view(), name='schedule-detail'),
    path('<uuid:schedule_id>/retry/', ScheduleRetryView.as_view(), name='schedule-retry'),
]
