from datetime import datetime

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import PlatformAccount
from apps.content.models import PostVariant
from apps.scheduler.models import Schedule
from apps.scheduler.serializers import ScheduleCreateSerializer, ScheduleSerializer
from core.permissions import IsVerifiedUser
from services import schedule_service


class ScheduleListCreateView(APIView):
    permission_classes = [IsVerifiedUser]

    def get(self, request):
        schedules = Schedule.objects.filter(post_variant__post__user=request.user)
        status_filter = request.query_params.get('status')
        platform = request.query_params.get('platform')
        start = request.query_params.get('start')
        end = request.query_params.get('end')

        if status_filter:
            schedules = schedules.filter(status=status_filter)
        if platform:
            schedules = schedules.filter(platform_account__platform__slug=platform)
        if start:
            schedules = schedules.filter(scheduled_at__gte=start)
        if end:
            schedules = schedules.filter(scheduled_at__lte=end)

        return Response(ScheduleSerializer(schedules, many=True).data)

    def post(self, request):
        serializer = ScheduleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        post_variant = PostVariant.objects.get(
            id=data['post_variant_id'], post__user=request.user
        )
        platform_account = PlatformAccount.objects.get(
            id=data['platform_account_id'], user=request.user
        )
        schedule = schedule_service.create_schedule(
            post_variant=post_variant,
            platform_account=platform_account,
            scheduled_at=data['scheduled_at'],
        )
        return Response(ScheduleSerializer(schedule).data, status=status.HTTP_201_CREATED)


class ScheduleDetailView(APIView):
    permission_classes = [IsVerifiedUser]

    def get(self, request, schedule_id):
        schedule = Schedule.objects.get(
            id=schedule_id, post_variant__post__user=request.user
        )
        return Response(ScheduleSerializer(schedule).data)

    def delete(self, request, schedule_id):
        schedule = Schedule.objects.get(
            id=schedule_id, post_variant__post__user=request.user
        )
        schedule_service.cancel_schedule(schedule)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ScheduleRetryView(APIView):
    permission_classes = [IsVerifiedUser]

    def post(self, request, schedule_id):
        schedule = Schedule.objects.get(
            id=schedule_id, post_variant__post__user=request.user
        )
        schedule = schedule_service.retry_schedule_now(schedule)
        return Response(ScheduleSerializer(schedule).data)


class ScheduleCalendarView(APIView):
    permission_classes = [IsVerifiedUser]

    def get(self, request):
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        if not start or not end:
            return Response(
                {'detail': 'start and end query params required (ISO dates).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        start_date = datetime.fromisoformat(start).date()
        end_date = datetime.fromisoformat(end).date()
        calendar = schedule_service.get_calendar_view(request.user, start_date, end_date)
        return Response(calendar)
